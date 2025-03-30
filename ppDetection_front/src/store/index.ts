import { defineStore} from 'pinia'

export const mainStore = defineStore('main',{
  state:()=>{
    return {
      helloPinia:'欢迎回来!'
    }
  },
  getters:{},
  actions:{}
})