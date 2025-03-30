import json
import os
import cv2
import yaml
from functools import reduce
import numpy as np
import paddle
from paddle.inference import Config
from paddle.inference import create_predictor
from models.submission.PaddleDetection.deploy.python.preprocess import preprocess, Resize, NormalizeImage, Permute, PadStride
from models.submission.PaddleDetection.deploy.python.utils import argsparser, Timer, get_current_memory_mb
import logging

# 配置日志记录
logging.basicConfig(filename='log.txt', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

class PredictConfig():
    """set config of preprocess, postprocess and visualize
    Args:
        model_dir (str): root path of model.yml
    """

    def __init__(self, model_dir):
        # parsing Yaml config for Preprocess
        deploy_file = os.path.join(model_dir, 'infer_cfg.yml')
        try:
            with open(deploy_file) as f:
                yml_conf = yaml.safe_load(f)
            self.arch = yml_conf['arch']
            self.preprocess_infos = yml_conf['Preprocess']
            self.min_subgraph_size = yml_conf['min_subgraph_size']
            self.labels = yml_conf['label_list']
            self.mask = False
            self.use_dynamic_shape = yml_conf['use_dynamic_shape']
            if 'mask' in yml_conf:
                self.mask = yml_conf['mask']
            self.tracker = None
            if 'tracker' in yml_conf:
                self.tracker = yml_conf['tracker']
            if 'NMS' in yml_conf:
                self.nms = yml_conf['NMS']
            if 'fpn_stride' in yml_conf:
                self.fpn_stride = yml_conf['fpn_stride']
            self.print_config()
        except Exception as e:
            logging.error(f"Failed to load config from {deploy_file}: {e}")
            raise

    def print_config(self):
        logging.info('%s: %s' % ('Model Arch', self.arch))
        for op_info in self.preprocess_infos:
            logging.info('--%s: %s' % ('transform op', op_info['type']))


def get_test_images(infer_file):
    try:
        with open(infer_file, 'r') as f:
            dirs = f.readlines()
        images = []
        for dir in dirs:
            images.append(eval(repr(dir.replace('\n', ''))).replace('\\', '/'))
        assert len(images) > 0, "no image found in {}".format(infer_file)
        return images
    except Exception as e:
        logging.error(f"Failed to get test images from {infer_file}: {e}")
        raise


def load_predictor(model_dir):
    try:
        config = Config(
            os.path.join(model_dir, 'model.pdmodel'),
            os.path.join(model_dir, 'model.pdiparams'))
        # initial GPU memory(M), device ID
        config.enable_use_gpu(2000, 0)
        # optimize graph and fuse op
        config.switch_ir_optim(True)
        # disable print log when predict
        config.disable_glog_info()
        # enable shared memory
        config.enable_memory_optim()
        # disable feed, fetch OP, needed by zero_copy_run
        config.switch_use_feed_fetch_ops(False)
        predictor = create_predictor(config)
        return predictor, config
    except Exception as e:
        logging.error(f"Failed to load predictor from {model_dir}: {e}")
        raise


def create_inputs(imgs, im_info):
    inputs = {}

    im_shape = []
    scale_factor = []
    for e in im_info:
        im_shape.append(np.array((e['im_shape'],)).astype('float32'))
        scale_factor.append(np.array((e['scale_factor'],)).astype('float32'))

    origin_scale_factor = np.concatenate(scale_factor, axis=0)

    imgs_shape = [[e.shape[1], e.shape[2]] for e in imgs]
    max_shape_h = max([e[0] for e in imgs_shape])
    max_shape_w = max([e[1] for e in imgs_shape])
    padding_imgs = []
    padding_imgs_shape = []
    padding_imgs_scale = []
    for img in imgs:
        im_c, im_h, im_w = img.shape[:]
        padding_im = np.zeros(
            (im_c, max_shape_h, max_shape_w), dtype=np.float32)
        padding_im[:, :im_h, :im_w] = np.array(img, dtype=np.float32)
        padding_imgs.append(padding_im)
        padding_imgs_shape.append(
            np.array([max_shape_h, max_shape_w]).astype('float32'))
        rescale = [float(max_shape_h) / float(im_h), float(max_shape_w) / float(im_w)]
        padding_imgs_scale.append(np.array(rescale).astype('float32'))
    inputs['image'] = np.stack(padding_imgs, axis=0)
    inputs['im_shape'] = np.stack(padding_imgs_shape, axis=0)
    inputs['scale_factor'] = origin_scale_factor
    return inputs


class Detector(object):

    def __init__(self,
                 pred_config,
                 model_dir,
                 device='GPU',
                 run_mode='paddle',
                 batch_size=1,
                 trt_min_shape=1,
                 trt_max_shape=1280,
                 trt_opt_shape=640,
                 trt_calib_mode=False,
                 cpu_threads=1,
                 enable_mkldnn=False):
        self.pred_config = pred_config
        try:
            self.predictor, self.config = load_predictor(model_dir)
            self.det_times = Timer()
            self.cpu_mem, self.gpu_mem, self.gpu_util = 0, 0, 0
            self.preprocess_ops = self.get_ops()
        except Exception as e:
            logging.error(f"Failed to initialize detector: {e}")
            raise

    def get_ops(self):
        preprocess_ops = []
        for op_info in self.pred_config.preprocess_infos:
            new_op_info = op_info.copy()
            op_type = new_op_info.pop('type')
            preprocess_ops.append(eval(op_type)(**new_op_info))
        return preprocess_ops

    def predict(self, inputs):
        try:
            # preprocess
            input_names = self.predictor.get_input_names()
            for i in range(len(input_names)):
                input_tensor = self.predictor.get_input_handle(input_names[i])
                input_tensor.copy_from_cpu(inputs[input_names[i]])

            np_boxes, np_boxes_num = [], []

            # model_prediction
            self.predictor.run()
            np_boxes.clear()
            np_boxes_num.clear()
            output_names = self.predictor.get_output_names()
            num_outs = int(len(output_names) / 2)

            for out_idx in range(num_outs):
                np_boxes.append(
                    self.predictor.get_output_handle(output_names[out_idx])
                    .copy_to_cpu())
                np_boxes_num.append(
                    self.predictor.get_output_handle(output_names[
                        out_idx + num_outs]).copy_to_cpu())

            np_boxes, np_boxes_num = np.array(np_boxes[0]), np.array(np_boxes_num[0])
            return dict(boxes=np_boxes, boxes_num=np_boxes_num)
        except Exception as e:
            logging.error(f"Failed to predict: {e}")
            raise


def predict_image(detector, image_list, result_path, threshold):
    c_results = {"result": []}

    for index in range(len(image_list)):
        # 检测模型图像预处理
        input_im_lst = []
        input_im_info_lst = []

        im_path = image_list[index]
        try:
            im, im_info = preprocess(im_path, detector.preprocess_ops)
        except Exception as e:
            logging.error(f"Failed to preprocess image {im_path}: {e}")
            continue

        input_im_lst.append(im)
        input_im_info_lst.append(im_info)
        inputs = create_inputs(input_im_lst, input_im_info_lst)

        image_id = os.path.basename(im_path)

        # 检测模型预测结果
        try:
            det_results = detector.predict(inputs)
        except Exception as e:
            logging.error(f"Failed to predict image {im_path}: {e}")
            continue

        # 检测模型写结果
        im_bboxes_num = det_results['boxes_num'][0]

        if im_bboxes_num > 0:
            bbox_results = det_results['boxes'][0:im_bboxes_num, 2:]
            id_results = det_results['boxes'][0:im_bboxes_num, 0]
            score_results = det_results['boxes'][0:im_bboxes_num, 1]

            for idx in range(im_bboxes_num):
                if float(score_results[idx]) >= threshold:
                    width = float(bbox_results[idx][2]) - float(bbox_results[idx][0])
                    height = float(bbox_results[idx][3]) - float(bbox_results[idx][1])
                    y = float(bbox_results[idx][1]) + height / 2
                    x = float(bbox_results[idx][0]) + width / 2
                    c_results["result"].append({"image_id": image_id,
                                                "type": detector.pred_config.labels[int(id_results[idx])],
                                                "x": x,
                                                "y": y,
                                                "width": width,
                                                "height": height,
                                                "segmentation": []})

    # 写文件
    try:
        with open(result_path, 'w') as ft:
            json.dump(c_results, ft)
    except Exception as e:
        logging.error(f"Failed to write results to {result_path}: {e}")
        raise

    return c_results

def draw_bboxes_on_image(image_path, json_data, output_path):
    # 读取JSON文件
    results = json_data['result']

    try:
        image = cv2.imread(image_path)
        if image is None:
            logging.error(f"无法读取图片: {image_path}")
            return
    except Exception as e:
        logging.error(f"Failed to read image {image_path}: {e}")
        return

    for res in results:
        if res['type'] == 'pinpang':
            x, y, width, height = int(res['x']), int(res['y']), int(res['width']), int(res['height'])
            # 画框 (红色, 2像素厚度)
            cv2.rectangle(image, (int(x - width / 2), int(y - height / 2)), (int(x + width / 2), int(y + height / 2)), (0, 0, 255), 2)
    try:
        cv2.imwrite(output_path, image)
    except Exception as e:
        logging.error(f"Failed to write image to {output_path}: {e}")


def draw_boxes_from_json(result_log_path, output_folder):
    try:
        with open(result_log_path, 'r') as f:
            results = json.load(f)
        for res in results['result']:
            image_id = res['image_id']
            image_path = os.path.join(os.path.dirname(result_log_path), image_id)
            output_path = os.path.join(output_folder, image_id)
            draw_bboxes_on_image(image_path, {'result': [res]}, output_path)
    except Exception as e:
        logging.error(f"Failed to draw boxes from json: {e}")

def predict_single_image(image_path, det_model_path, output_log_path, result_log_path, threshold):
    # 生成output_log.txt文件
    try:
        with open(output_log_path, "w") as file:
            file.write(image_path + "\n")
    except Exception as e:
        logging.error(f"Failed to write output log to {output_log_path}: {e}")
        raise

    # 根据output_log.txt生成result_log.json文件
    try:
        pred_config = PredictConfig(det_model_path)
        detector = Detector(pred_config, det_model_path)
        img_list = get_test_images(output_log_path)
        results = predict_image(detector, img_list, result_log_path, threshold)
        return results
    except Exception as e:
        logging.error(f"Failed to predict single image: {e}")
        raise