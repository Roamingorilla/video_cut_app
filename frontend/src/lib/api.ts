import axios from 'axios';
import { auth } from './firebase';

const api = axios.create({
    baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
    headers: {
        'Content-Type': 'application/json',
    },
});

// Add auth token to requests
api.interceptors.request.use(
    async (config) => {
        const user = auth.currentUser;
        console.log('🔍 API Request Interceptor:', {
            url: config.url,
            hasUser: !!user,
            userEmail: user?.email
        });

        if (user) {
            try {
                const token = await user.getIdToken();
                config.headers.Authorization = `Bearer ${token}`;
                console.log('✅ Token added to request:', token.substring(0, 20) + '...');
            } catch (error) {
                console.error('❌ Failed to get ID token:', error);
            }
        } else {
            console.log('⚠️ No user logged in, skipping token');
        }
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Handle response errors
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response?.status === 401) {
            // Token expired or invalid
            console.error('Authentication error');
        }
        return Promise.reject(error);
    }
);

// Upload video file
export const uploadVideo = async (
    file: File,
    numClips: number = 5,
    clipDurationMin: number = 20,
    clipDurationMax: number = 60,
    subtitleConfig?: any,
    onProgress?: (percent: number) => void
) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('num_clips', numClips.toString());
    formData.append('clip_duration_min', clipDurationMin.toString());
    formData.append('clip_duration_max', clipDurationMax.toString());

    if (subtitleConfig) {
        formData.append('subtitle_config', JSON.stringify(subtitleConfig));
    }

    return api.post('/api/upload', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
            if (onProgress && progressEvent.total) {
                const percentCompleted = Math.round(
                    (progressEvent.loaded * 100) / progressEvent.total
                );
                onProgress(percentCompleted);
            }
        },
    });
};

export default api;

