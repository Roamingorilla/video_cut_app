import React, { useState, useCallback } from 'react';
import { Upload, X, FileVideo, CheckCircle } from 'lucide-react';

interface FileUploadProps {
    onFileSelect: (file: File) => void;
    onFileRemove: () => void;
    selectedFile: File | null;
    uploading: boolean;
    uploadProgress: number;
}

export default function FileUpload({
    onFileSelect,
    onFileRemove,
    selectedFile,
    uploading,
    uploadProgress
}: FileUploadProps) {
    const [dragActive, setDragActive] = useState(false);

    const handleDrag = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === "dragenter" || e.type === "dragover") {
            setDragActive(true);
        } else if (e.type === "dragleave") {
            setDragActive(false);
        }
    }, []);

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        setDragActive(false);

        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFile(e.dataTransfer.files[0]);
        }
    }, []);

    const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
        e.preventDefault();
        if (e.target.files && e.target.files[0]) {
            handleFile(e.target.files[0]);
        }
    }, []);

    const handleFile = (file: File) => {
        // Validate file type
        const validTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/x-matroska', 'video/webm'];
        if (!validTypes.includes(file.type)) {
            alert('Please upload a valid video file (MP4, MOV, AVI, MKV, WebM)');
            return;
        }

        // Validate file size (500MB)
        const maxSize = 500 * 1024 * 1024;
        if (file.size > maxSize) {
            alert('File size must be less than 500MB');
            return;
        }

        onFileSelect(file);
    };

    const formatFileSize = (bytes: number) => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
    };

    if (selectedFile) {
        return (
            <div className="glass-dark p-6 rounded-2xl">
                <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center space-x-3">
                        <FileVideo className="w-10 h-10 text-purple-400" />
                        <div>
                            <p className="text-white font-semibold">{selectedFile.name}</p>
                            <p className="text-gray-400 text-sm">{formatFileSize(selectedFile.size)}</p>
                        </div>
                    </div>
                    {!uploading && (
                        <button
                            onClick={onFileRemove}
                            className="text-gray-400 hover:text-red-400 transition-colors"
                        >
                            <X className="w-6 h-6" />
                        </button>
                    )}
                </div>

                {uploading && (
                    <div className="space-y-2">
                        <div className="flex justify-between text-sm">
                            <span className="text-gray-300">Uploading...</span>
                            <span className="text-purple-400 font-semibold">{uploadProgress}%</span>
                        </div>
                        <div className="w-full bg-gray-700 rounded-full h-2">
                            <div
                                className="progress-bar h-2"
                                style={{ width: `${uploadProgress}%` }}
                            />
                        </div>
                    </div>
                )}

                {!uploading && (
                    <div className="flex items-center space-x-2 text-green-400">
                        <CheckCircle className="w-5 h-5" />
                        <span className="text-sm">Ready to process</span>
                    </div>
                )}
            </div>
        );
    }

    return (
        <div
            className={`glass-dark p-8 rounded-2xl border-2 border-dashed transition-all ${dragActive
                    ? 'border-purple-400 bg-purple-500/10'
                    : 'border-gray-600 hover:border-purple-500'
                }`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
        >
            <input
                type="file"
                id="file-upload"
                className="hidden"
                accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska,video/webm"
                onChange={handleChange}
            />

            <label
                htmlFor="file-upload"
                className="flex flex-col items-center justify-center cursor-pointer"
            >
                <Upload className="w-16 h-16 text-purple-400 mb-4" />
                <p className="text-white text-lg font-semibold mb-2">
                    Drop your video here or click to browse
                </p>
                <p className="text-gray-400 text-sm mb-4">
                    Supports MP4, MOV, AVI, MKV, WebM (max 500MB)
                </p>
                <button
                    type="button"
                    className="btn-secondary"
                    onClick={() => document.getElementById('file-upload')?.click()}
                >
                    Select File
                </button>
            </label>
        </div>
    );
}
