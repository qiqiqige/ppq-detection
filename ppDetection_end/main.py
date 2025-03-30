from flask import Flask, request, jsonify
import os
from models import predict_all
import shutil
import logging
from flask_cors import CORS


logging.basicConfig(filename='log.txt', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'images')
app.config['OUTPUT_FOLDER'] = os.path.join('static', 'output')
CORS(app, origins="http://localhost:5173")

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

global image_path

@app.route('/upload_image', methods=['POST'])
def upload_image():
    logging.info('Received an upload_image request.')
    if 'image' not in request.files:
        logging.warning('No file uploaded')
        return jsonify({'message': '没有上传文件', 'image_path': ''}), 400

    file = request.files['image']
    if file.filename == '':
        logging.warning('No file selected')
        return jsonify({'message': '没有选择文件', 'image_path': ''}), 400

    if file:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        try:
            logging.info(f'Attempting to save image to {image_path}')
            file.save(image_path)

            image_url = f'http://127.0.0.1:5000/{image_path.replace(os.sep, "/")}'
            logging.info(f'Image uploaded successfully: {image_url}')
            return jsonify({'message': '上传成功', 'image_path': image_url}), 200
        except Exception as e:
            logging.error(f"Failed to save image: {e}")
            return jsonify({'message': '保存图片失败，请重试', 'image_path': ''}), 500

@app.route('/predict_image', methods=['POST'])
def predict_image():
    data = request.json
    image_path = data.get('image_path', '')

    if not os.path.exists(image_path.replace('http://127.0.0.1:5000/', '')):
        logging.warning(f'Image not found: {image_path}')
        return jsonify({'message': '图片不存在', 'image_path': ''}), 400

    det_model_path = "models/submission/model/"
    threshold = 0.3
    output_log_path = os.path.join(app.config['OUTPUT_FOLDER'], "output_log.txt")
    result_log_path = os.path.join(app.config['OUTPUT_FOLDER'], "result_log.json")

    try:
        results = predict_all.predict_single_image(image_path.replace('http://127.0.0.1:5000/', ''), det_model_path, output_log_path, result_log_path, threshold)
        output_image_path = os.path.join(app.config['OUTPUT_FOLDER'], os.path.basename(image_path.replace('http://127.0.0.1:5000/', '')))
        if results['result']:
            predict_all.draw_bboxes_on_image(image_path.replace('http://127.0.0.1:5000/', ''), results, output_image_path)

            output_image_url = f'http://127.0.0.1:5000/{output_image_path.replace(os.sep, "/")}'
            logging.info(f'Prediction successful, table tennis ball detected: {output_image_url}')
            return jsonify({'message': '预测成功，检测到乒乓球', 'image_path': output_image_url}), 200
        else:
            try:
                shutil.copy2(image_path.replace('http://127.0.0.1:5000/', ''), output_image_path)  # 如果没有检测到乒乓球，直接复制图片到输出文件夹

                output_image_url = f'http://127.0.0.1:5000/{output_image_path.replace(os.sep, "/")}'
                logging.info(f'Prediction successful, no table tennis ball detected: {output_image_url}')
                return jsonify({'message': '预测成功，该图片不含乒乓球', 'image_path': output_image_url}), 200
            except Exception as e:
                logging.error(f"Failed to copy image: {e}")
                return jsonify({'message': '复制图片失败，请重试', 'image_path': ''}), 500
    except Exception as e:
        logging.error(f"Prediction failed: {e}")
        return jsonify({'message': '预测失败，请重试', 'image_path': ''}), 500

@app.route('/get_images', methods=['GET'])
def get_images():
    output_folder = app.config['OUTPUT_FOLDER']
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif']
    image_paths = []
    for root, dirs, files in os.walk(output_folder):
        for file in files:
            if any(file.lower().endswith(ext) for ext in image_extensions):
                image_path = os.path.join(root, file)
                image_url = f'http://127.0.0.1:5000/{image_path.replace(os.sep, "/")}'
                image_paths.append(image_url)
    return jsonify({'image_paths': image_paths})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)