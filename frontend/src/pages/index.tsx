import { useState } from 'react';
import Head from 'next/head';
import Link from 'next/link';
import { useAuth } from '../contexts/AuthContext';
import { useTokens } from '../contexts/TokenContext';
import { Sparkles, Video, Zap, Crown, Link as LinkIcon, Upload, ChevronDown, ChevronUp, Settings } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { uploadVideo } from '../lib/api';
import FileUpload from '../components/FileUpload';
import SubtitleCustomizer, { SubtitleConfig } from '../components/SubtitleCustomizer';

export default function Home() {
    const { user, logout } = useAuth();
    const { balance, subscriptionPlan } = useTokens();
    const [inputMode, setInputMode] = useState<'url' | 'upload'>('url');
    const [url, setUrl] = useState('');
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [processing, setProcessing] = useState(false);
    const [jobId, setJobId] = useState<string | null>(null);
    const [progress, setProgress] = useState(0);
    const [currentStage, setCurrentStage] = useState('');
    const [clips, setClips] = useState<any[]>([]);
    const [showSubtitleOptions, setShowSubtitleOptions] = useState(false);

    // Subtitle configuration state
    const [subtitleConfig, setSubtitleConfig] = useState<SubtitleConfig>({
        enabled: true,
        fontSize: 48,
        fontFamily: 'Arial',
        position: 'bottom',
        positionYPercent: 75,
        textColor: '#FFFFFF',
        outlineColor: '#000000',
        outlineWidth: 3,
        backgroundEnabled: true,
        backgroundColor: 'rgba(255, 215, 0, 200)',
        language: 'en',
        style: 'karaoke',
        // Animation settings
        animationType: 'pop',
        animationDuration: 0.3,
        animationIntensity: 1.0,
        // AI settings
        aiKeywordDetection: false,
        keywordHighlightColor: 'yellow',
        keywordSensitivity: 0.7,
        // Beat sync settings
        beatSyncEnabled: false,
        beatSensitivity: 0.5,
        beatSyncOffset: 0.0,
        // Emphasis settings
        emphasisScaleFactor: 1.5,
        emphasisColor: 'gold',
        // Colored highlight settings
        highlightColors: ['yellow', 'green', 'white'],
        // Bold hook settings
        hookDuration: 5.0,
        hookFontScale: 1.8,
        // Words per line
        maxWordsPerLine: 2
    });

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        if (!user) {
            toast.error('Please sign in to continue');
            return;
        }

        if (inputMode === 'url') {
            if (!url.includes('youtube.com') && !url.includes('youtu.be')) {
                toast.error('Please enter a valid YouTube URL');
                return;
            }

            try {
                setProcessing(true);
                setProgress(0);
                setClips([]);

                const response = await api.post('/api/process', {
                    url,
                    num_clips: 5,
                    clip_duration: [20, 60],
                    subtitle_config: subtitleConfig
                });

                const newJobId = response.data.job_id;
                setJobId(newJobId);

                toast.success('Processing started!');
                pollJobStatus(newJobId);
            } catch (error: any) {
                console.error('Processing error:', error);
                if (error.response?.status === 402) {
                    toast.error('Insufficient tokens. Please upgrade your plan.');
                } else {
                    toast.error(error.response?.data?.detail || 'Failed to start processing');
                }
                setProcessing(false);
            }
        } else {
            if (!selectedFile) {
                toast.error('Please select a video file');
                return;
            }

            try {
                setProcessing(true);
                setProgress(0);
                setClips([]);

                const response = await uploadVideo(
                    selectedFile,
                    5,
                    20,
                    60,
                    subtitleConfig,
                    (percent) => setUploadProgress(percent)
                );

                const newJobId = response.data.job_id;
                setJobId(newJobId);

                toast.success('Upload complete! Processing started...');
                pollJobStatus(newJobId);
            } catch (error: any) {
                console.error('Upload error:', error);
                if (error.response?.status === 402) {
                    toast.error('Insufficient tokens. Please upgrade your plan.');
                } else {
                    toast.error(error.response?.data?.detail || 'Failed to upload video');
                }
                setProcessing(false);
                setUploadProgress(0);
            }
        }
    };

    const pollJobStatus = async (jobId: string) => {
        const interval = setInterval(async () => {
            try {
                const response = await api.get(`/api/status/${jobId}`);
                const job = response.data;

                setProgress(job.progress);
                setCurrentStage(job.current_stage);

                if (job.status === 'completed') {
                    console.log('✅ Job completed:', job);
                    console.log('📦 Clips received:', job.clips);
                    console.log('📊 Clips count:', job.clips?.length || 0);
                    setClips(job.clips || []);
                    setProcessing(false);
                    clearInterval(interval);
                    toast.success('Processing complete! 🎉');
                } else if (job.status === 'failed') {
                    setProcessing(false);
                    clearInterval(interval);
                    toast.error(job.error || 'Processing failed');
                }
            } catch (error) {
                console.error('Status check error:', error);
                clearInterval(interval);
                setProcessing(false);
            }
        }, 2000);
    };

    return (
        <>
            <Head>
                <title>YouTube Shorts Generator - AI-Powered Viral Clips</title>
            </Head>

            <div className="min-h-screen bg-gradient-to-br from-black via-gray-900 to-black">
                {/* Header */}
                <header className="glass-dark border-b border-purple-500/20">
                    <div className="container mx-auto px-4 py-4 flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                            <Video className="w-8 h-8 text-purple-400" />
                            <h1 className="text-2xl font-bold text-white">Shorts Generator</h1>
                        </div>

                        <div className="flex items-center space-x-4">
                            <Link href="/pricing">
                                <button className="btn-ghost">Pricing</button>
                            </Link>

                            {user ? (
                                <>
                                    <div className="glass px-4 py-2 rounded-full flex items-center space-x-2">
                                        <Zap className="w-5 h-5 text-yellow-400" />
                                        <span className="text-white font-semibold">{balance} tokens</span>
                                    </div>
                                    {subscriptionPlan !== 'free' && (
                                        <div className="bg-gradient-to-r from-purple-600 to-purple-500 px-4 py-2 rounded-full flex items-center space-x-2">
                                            <Crown className="w-5 h-5 text-white" />
                                            <span className="text-white font-semibold capitalize">{subscriptionPlan}</span>
                                        </div>
                                    )}
                                    <button
                                        onClick={logout}
                                        className="text-gray-300 hover:text-purple-400 transition-colors"
                                    >
                                        Sign Out
                                    </button>
                                </>
                            ) : (
                                <Link href="/signin">
                                    <button className="btn-primary">Sign In</button>
                                </Link>
                            )}
                        </div>
                    </div>
                </header>

                {/* Main Content */}
                <main className="container mx-auto px-4 py-12">
                    {/* Hero Section */}
                    <div className="text-center mb-12 animate-fade-in">
                        <h2 className="text-5xl md:text-6xl font-bold text-white mb-4">
                            Turn Any Video Into
                            <span className="gradient-text block">Viral Shorts</span>
                        </h2>
                        <p className="text-xl text-gray-300 mb-8">
                            AI-powered clip generation with auto-captions and smart editing
                        </p>
                    </div>

                    {/* Input Section */}
                    <div className="max-w-3xl mx-auto mb-12">
                        {/* Tab Switcher */}
                        <div className="flex space-x-4 mb-6">
                            <button
                                onClick={() => setInputMode('url')}
                                className={`flex-1 py-3 px-6 rounded-xl font-semibold transition-all ${inputMode === 'url'
                                    ? 'bg-purple-600 text-white'
                                    : 'glass-dark text-gray-300 hover:text-white'
                                    }`}
                            >
                                <LinkIcon className="w-5 h-5 inline mr-2" />
                                YouTube URL
                            </button>
                            <button
                                onClick={() => setInputMode('upload')}
                                className={`flex-1 py-3 px-6 rounded-xl font-semibold transition-all ${inputMode === 'upload'
                                    ? 'bg-purple-600 text-white'
                                    : 'glass-dark text-gray-300 hover:text-white'
                                    }`}
                            >
                                <Upload className="w-5 h-5 inline mr-2" />
                                Upload Video
                            </button>
                        </div>

                        <form onSubmit={handleSubmit} className="space-y-4">
                            {inputMode === 'url' ? (
                                <div className="glass-dark p-8 rounded-2xl">
                                    <label className="block text-white text-lg font-semibold mb-4">
                                        YouTube Video URL
                                    </label>
                                    <div className="flex space-x-4">
                                        <input
                                            type="text"
                                            value={url}
                                            onChange={(e) => setUrl(e.target.value)}
                                            placeholder="https://www.youtube.com/watch?v=..."
                                            className="flex-1 px-6 py-4 rounded-xl bg-white/10 border border-white/20 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
                                            disabled={processing}
                                        />
                                        <button
                                            type="submit"
                                            disabled={processing || !url}
                                            className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
                                        >
                                            <Sparkles className="w-5 h-5" />
                                            <span>{processing ? 'Processing...' : 'Generate Shorts'}</span>
                                        </button>
                                    </div>
                                </div>
                            ) : (
                                <div className="space-y-4">
                                    <FileUpload
                                        onFileSelect={setSelectedFile}
                                        onFileRemove={() => setSelectedFile(null)}
                                        selectedFile={selectedFile}
                                        uploading={processing && uploadProgress < 100}
                                        uploadProgress={uploadProgress}
                                    />
                                    {selectedFile && (
                                        <button
                                            type="submit"
                                            disabled={processing}
                                            className="w-full btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
                                        >
                                            <Sparkles className="w-5 h-5" />
                                            <span>{processing ? 'Processing...' : 'Generate Shorts'}</span>
                                        </button>
                                    )}
                                </div>
                            )}

                            {/* Subtitle Customization Panel */}
                            <div className="glass-dark p-6 rounded-2xl">
                                <button
                                    type="button"
                                    onClick={() => setShowSubtitleOptions(!showSubtitleOptions)}
                                    className="w-full flex items-center justify-between text-white font-semibold hover:text-purple-400 transition-colors"
                                >
                                    <div className="flex items-center space-x-2">
                                        <Settings className="w-5 h-5" />
                                        <span>Subtitle Options</span>
                                    </div>
                                    {showSubtitleOptions ? (
                                        <ChevronUp className="w-5 h-5" />
                                    ) : (
                                        <ChevronDown className="w-5 h-5" />
                                    )}
                                </button>

                                {showSubtitleOptions && (
                                    <div className="mt-6 pt-6 border-t border-gray-700">
                                        <SubtitleCustomizer
                                            config={subtitleConfig}
                                            onChange={setSubtitleConfig}
                                        />
                                    </div>
                                )}
                            </div>
                        </form>
                    </div>

                    {/* Progress Tracker */}
                    {processing && (
                        <div className="max-w-3xl mx-auto mb-12 animate-slide-up">
                            <div className="glass-dark p-8 rounded-2xl">
                                <div className="mb-4">
                                    <div className="flex justify-between items-center mb-2">
                                        <span className="text-white font-semibold capitalize">
                                            {currentStage.replace('_', ' ')}
                                        </span>
                                        <span className="text-purple-400 font-bold">{progress}%</span>
                                    </div>
                                    <div className="w-full bg-gray-700 rounded-full h-3">
                                        <div
                                            className="progress-bar h-3"
                                            style={{ width: `${progress}%` }}
                                        />
                                    </div>
                                </div>
                                <p className="text-gray-300 text-sm">
                                    This may take a few minutes. Don't close this page.
                                </p>
                            </div>
                        </div>
                    )}

                    {/* Clips Display */}
                    {clips.length > 0 && (
                        <div className="max-w-7xl mx-auto animate-fade-in">
                            <div className="flex items-center justify-between mb-8">
                                <h3 className="text-4xl font-bold text-white">
                                    🎬 Your Viral Shorts <span className="text-purple-400">({clips.length})</span>
                                </h3>
                                <a
                                    href={`${process.env.NEXT_PUBLIC_API_URL}/api/download/zip/${jobId}`}
                                    download
                                    className="btn-secondary flex items-center space-x-2"
                                >
                                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a 3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                                    </svg>
                                    <span>Download All</span>
                                </a>
                            </div>

                            <div className="space-y-6">
                                {clips.map((clip, index) => (
                                    <div key={clip.clip_id} className="glass-dark rounded-2xl overflow-hidden hover:shadow-2xl transition-all duration-300">
                                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 p-6">
                                            {/* Left: Video Preview */}
                                            <div className="space-y-4">
                                                <div className="aspect-[9/16] bg-black rounded-xl overflow-hidden relative group">
                                                    <video
                                                        src={`${process.env.NEXT_PUBLIC_API_URL}/api/download/${jobId}/${index}`}
                                                        poster={`${process.env.NEXT_PUBLIC_API_URL}/api/download/thumbnail/${jobId}/${index}`}
                                                        controls
                                                        className="w-full h-full object-contain"
                                                    />
                                                    <div className="absolute top-3 right-3 bg-black/70 px-3 py-1 rounded-full text-white text-sm font-semibold">
                                                        {clip.duration.toFixed(1)}s
                                                    </div>
                                                </div>

                                                {/* Download Button */}
                                                <a
                                                    href={`${process.env.NEXT_PUBLIC_API_URL}/api/download/${jobId}/${index}`}
                                                    download
                                                    className="btn-primary w-full text-center flex items-center justify-center space-x-2"
                                                >
                                                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                                                    </svg>
                                                    <span>Download Clip</span>
                                                </a>
                                            </div>

                                            {/* Right: Metadata */}
                                            <div className="space-y-6">
                                                {/* Title */}
                                                <div>
                                                    <label className="text-sm text-gray-400 mb-2 block">📝 Title</label>
                                                    <div className="bg-gray-800/50 rounded-lg p-4 border border-gray-700">
                                                        <h4 className="text-xl font-bold text-white">{clip.title}</h4>
                                                    </div>
                                                </div>

                                                {/* Description */}
                                                <div>
                                                    <label className="text-sm text-gray-400 mb-2 block">📄 Description</label>
                                                    <div className="bg-gray-800/50 rounded-lg p-4 border border-gray-700">
                                                        <p className="text-gray-300 text-sm leading-relaxed">
                                                            {clip.title_suggestions && clip.title_suggestions.length > 0
                                                                ? `Check out this amazing moment! ${clip.title_suggestions[0]}. Don't miss out on this viral content! 🔥`
                                                                : `Amazing viral short clip! Watch till the end! 🔥 #Shorts #Viral`
                                                            }
                                                        </p>
                                                    </div>
                                                </div>

                                                {/* Hashtags */}
                                                <div>
                                                    <label className="text-sm text-gray-400 mb-2 block">#️⃣ Hashtags</label>
                                                    <div className="bg-gray-800/50 rounded-lg p-4 border border-gray-700">
                                                        <div className="flex flex-wrap gap-2">
                                                            {['Shorts', 'Viral', 'Trending', 'FYP', 'Explore'].map((tag) => (
                                                                <span
                                                                    key={tag}
                                                                    className="px-3 py-1 bg-purple-600/20 text-purple-300 rounded-full text-sm font-semibold border border-purple-500/30"
                                                                >
                                                                    #{tag}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    </div>
                                                </div>

                                                {/* Stats */}
                                                <div className="grid grid-cols-3 gap-3">
                                                    <div className="bg-gradient-to-br from-purple-600/20 to-purple-900/20 rounded-lg p-3 border border-purple-500/30">
                                                        <div className="text-xs text-gray-400 mb-1">Duration</div>
                                                        <div className="text-lg font-bold text-white">{clip.duration.toFixed(1)}s</div>
                                                    </div>
                                                    <div className="bg-gradient-to-br from-blue-600/20 to-blue-900/20 rounded-lg p-3 border border-blue-500/30">
                                                        <div className="text-xs text-gray-400 mb-1">Score</div>
                                                        <div className="text-lg font-bold text-white">{clip.score.toFixed(0)}</div>
                                                    </div>
                                                    <div className="bg-gradient-to-br from-green-600/20 to-green-900/20 rounded-lg p-3 border border-green-500/30">
                                                        <div className="text-xs text-gray-400 mb-1">Clip</div>
                                                        <div className="text-lg font-bold text-white">#{index + 1}</div>
                                                    </div>
                                                </div>

                                                {/* Copy Buttons */}
                                                <div className="grid grid-cols-2 gap-3">
                                                    <button
                                                        onClick={() => {
                                                            navigator.clipboard.writeText(clip.title);
                                                            toast.success('Title copied!');
                                                        }}
                                                        className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg text-white text-sm font-semibold transition-colors flex items-center justify-center space-x-2"
                                                    >
                                                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                                                        </svg>
                                                        <span>Copy Title</span>
                                                    </button>
                                                    <button
                                                        onClick={() => {
                                                            const hashtags = '#Shorts #Viral #Trending #FYP #Explore';
                                                            navigator.clipboard.writeText(hashtags);
                                                            toast.success('Hashtags copied!');
                                                        }}
                                                        className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg text-white text-sm font-semibold transition-colors flex items-center justify-center space-x-2"
                                                    >
                                                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 20l4-16m2 16l4-16M6 9h14M4 15h14" />
                                                        </svg>
                                                        <span>Copy Tags</span>
                                                    </button>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Features */}
                    {!processing && clips.length === 0 && (
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto mt-16">
                            {[
                                {
                                    icon: <Sparkles className="w-12 h-12" />,
                                    title: 'AI-Powered',
                                    description: 'Advanced AI identifies the most engaging moments automatically',
                                },
                                {
                                    icon: <Video className="w-12 h-12" />,
                                    title: 'Auto-Captions',
                                    description: 'Viral-style subtitles with emojis and dynamic highlighting',
                                },
                                {
                                    icon: <Zap className="w-12 h-12" />,
                                    title: 'Smart Editing',
                                    description: '9:16 format with face tracking and perfect framing',
                                },
                            ].map((feature, index) => (
                                <div key={index} className="glass-dark p-8 rounded-2xl text-center">
                                    <div className="text-purple-400 mb-4 flex justify-center">
                                        {feature.icon}
                                    </div>
                                    <h3 className="text-xl font-bold text-white mb-2">{feature.title}</h3>
                                    <p className="text-gray-300">{feature.description}</p>
                                </div>
                            ))}
                        </div>
                    )}
                </main>
            </div>
        </>
    );
}
