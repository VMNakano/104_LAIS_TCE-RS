import axios from 'axios';
import app from '../index'; // import the instance


let instance = axios.create({
    baseURL: 'http://172.16.140.201:5000/'    
});

instance.interceptors.request.use(config => {
    app.$Progress.start(); // for every request start the progress
    return config;
});

instance.interceptors.response.use(response => {
    app.$Progress.finish(); // finish when a response is received
    return response;
});

export const http = instance;