import React, { useState } from 'react';
import { Settings, Type, MapPin, Palette, Globe, Sparkles, Zap, Music } from 'lucide-react';

export interface SubtitleConfig {
    enabled: boolean;
    fontSize: number;
    fontFamily: string;
    position: string;
    positionYPercent: number;
    textColor: string;
    outlineColor: string;
    outlineWidth: number;
    backgroundEnabled: boolean;
    backgroundColor: string;
    language: string;
    style: string;
    // Animation settings
    animationType: string;
    animationDuration: number;
    animationIntensity: number;
    // AI settings
    aiKeywordDetection: boolean;
    keywordHighlightColor: string;
    keywordSensitivity: number;
    // Beat sync settings
    beatSyncEnabled: boolean;
    beatSensitivity: number;
    beatSyncOffset: number;
    // Emphasis settings
    emphasisScaleFactor: number;
    emphasisColor: string;
    // Colored highlight settings
    highlightColors: string[];
    // Bold hook settings
    hookDuration: number;
    hookFontScale: number;
    // Words per line
    maxWordsPerLine: number;
}

interface SubtitleCustomizerProps {
    config: SubtitleConfig;
    onChange: (config: SubtitleConfig) => void;
}

const SUBTITLE_STYLES = [
    {
        value: 'karaoke',
        label: 'Karaoke',
        description: 'Word-by-word highlighting (Opus Clip style)',
        icon: '🎤',
        category: 'Viral'
    },
    {
        value: 'ai_highlight',
        label: 'AI Highlight',
        description: 'AI-detected keyword emphasis',
        icon: '🤖',
        category: 'Viral'
    },
    {
        value: 'bold_hook',
        label: 'Bold Hook',
        description: 'Large bold text for hooks (MrBeast style)',
        icon: '🔥',
        category: 'Viral'
    },
    {
        value: 'animated_popup',
        label: 'Animated Popup',
        description: 'Pop, zoom, and slide animations',
        icon: '✨',
        category: 'Creative'
    },
    {
        value: 'colored_highlight',
        label: 'Colored Highlight',
        description: 'Yellow/green/white keyword highlights',
        icon: '🎨',
        category: 'Creative'
    },
    {
        value: 'minimal_clean',
        label: 'Minimal Clean',
        description: 'Simple, premium aesthetic',
        icon: '💎',
        category: 'Professional'
    },
    {
        value: 'beat_sync',
        label: 'Beat Sync',
        description: 'Synced to music beats',
        icon: '🎵',
        category: 'Creative'
    },
    {
        value: 'emphasis',
        label: 'Emphasis',
        description: 'Important words bigger/brighter',
        icon: '💪',
        category: 'Viral'
    }
];

const SubtitleCustomizer: React.FC<SubtitleCustomizerProps> = ({ config, onChange }) => {
    const [showAdvanced, setShowAdvanced] = useState(false);

    const updateConfig = (updates: Partial<SubtitleConfig>) => {
        onChange({ ...config, ...updates });
    };

    const selectedStyle = SUBTITLE_STYLES.find(s => s.value === config.style) || SUBTITLE_STYLES[0];

    // Group styles by category
    const stylesByCategory = SUBTITLE_STYLES.reduce((acc, style) => {
        if (!acc[style.category]) acc[style.category] = [];
        acc[style.category].push(style);
        return acc;
    }, {} as Record<string, typeof SUBTITLE_STYLES>);

    return (
        <div className="space-y-6">
            {/* Enable/Disable Toggle */}
            <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                    <Settings className="w-5 h-5 text-purple-400" />
                    <span className="text-white font-semibold">Enable Subtitles</span>
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                    <input
                        type="checkbox"
                        checked={config.enabled}
                        onChange={(e) => updateConfig({ enabled: e.target.checked })}
                        className="sr-only peer"
                    />
                    <div className="w-11 h-6 bg-gray-700 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-purple-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-purple-600"></div>
                </label>
            </div>

            {config.enabled && (
                <>
                    {/* Style Selector */}
                    <div className="space-y-3">
                        <div className="flex items-center space-x-2">
                            <Sparkles className="w-5 h-5 text-purple-400" />
                            <span className="text-white font-semibold">Subtitle Style</span>
                        </div>

                        {Object.entries(stylesByCategory).map(([category, styles]) => (
                            <div key={category} className="space-y-2">
                                <div className="text-xs text-gray-400 uppercase tracking-wider">{category}</div>
                                <div className="grid grid-cols-2 gap-2">
                                    {styles.map((style) => (
                                        <button
                                            key={style.value}
                                            onClick={() => updateConfig({ style: style.value })}
                                            className={`p-3 rounded-lg border-2 transition-all text-left ${config.style === style.value
                                                    ? 'border-purple-500 bg-purple-900/30'
                                                    : 'border-gray-700 bg-gray-800 hover:border-gray-600'
                                                }`}
                                        >
                                            <div className="flex items-center space-x-2 mb-1">
                                                <span className="text-xl">{style.icon}</span>
                                                <span className="text-white font-semibold text-sm">{style.label}</span>
                                            </div>
                                            <p className="text-xs text-gray-400">{style.description}</p>
                                        </button>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Style-Specific Options */}
                    {config.style === 'ai_highlight' && (
                        <div className="p-4 bg-purple-900/20 rounded-lg border border-purple-500/30 space-y-3">
                            <div className="flex items-center space-x-2">
                                <Sparkles className="w-4 h-4 text-purple-400" />
                                <span className="text-white font-semibold text-sm">AI Keyword Detection</span>
                            </div>

                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-400">Enable AI Detection</span>
                                <label className="relative inline-flex items-center cursor-pointer">
                                    <input
                                        type="checkbox"
                                        checked={config.aiKeywordDetection}
                                        onChange={(e) => updateConfig({ aiKeywordDetection: e.target.checked })}
                                        className="sr-only peer"
                                    />
                                    <div className="w-9 h-5 bg-gray-700 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-purple-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-purple-600"></div>
                                </label>
                            </div>

                            {config.aiKeywordDetection && (
                                <>
                                    <div>
                                        <label className="text-sm text-gray-400 block mb-1">
                                            Keyword Sensitivity: {(config.keywordSensitivity * 100).toFixed(0)}%
                                        </label>
                                        <input
                                            type="range"
                                            min="0.1"
                                            max="1.0"
                                            step="0.1"
                                            value={config.keywordSensitivity}
                                            onChange={(e) => updateConfig({ keywordSensitivity: parseFloat(e.target.value) })}
                                            className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                        />
                                    </div>

                                    <div>
                                        <label className="text-sm text-gray-400 block mb-1">Highlight Color</label>
                                        <input
                                            type="color"
                                            value={config.keywordHighlightColor.startsWith('#') ? config.keywordHighlightColor : '#ffff00'}
                                            onChange={(e) => updateConfig({ keywordHighlightColor: e.target.value })}
                                            className="w-full h-10 rounded cursor-pointer bg-gray-800 border border-gray-700"
                                        />
                                    </div>
                                </>
                            )}
                        </div>
                    )}

                    {config.style === 'beat_sync' && (
                        <div className="p-4 bg-purple-900/20 rounded-lg border border-purple-500/30 space-y-3">
                            <div className="flex items-center space-x-2">
                                <Music className="w-4 h-4 text-purple-400" />
                                <span className="text-white font-semibold text-sm">Beat Synchronization</span>
                            </div>

                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-400">Enable Beat Sync</span>
                                <label className="relative inline-flex items-center cursor-pointer">
                                    <input
                                        type="checkbox"
                                        checked={config.beatSyncEnabled}
                                        onChange={(e) => updateConfig({ beatSyncEnabled: e.target.checked })}
                                        className="sr-only peer"
                                    />
                                    <div className="w-9 h-5 bg-gray-700 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-purple-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-purple-600"></div>
                                </label>
                            </div>

                            {config.beatSyncEnabled && (
                                <div>
                                    <label className="text-sm text-gray-400 block mb-1">
                                        Beat Sensitivity: {(config.beatSensitivity * 100).toFixed(0)}%
                                    </label>
                                    <input
                                        type="range"
                                        min="0.1"
                                        max="1.0"
                                        step="0.1"
                                        value={config.beatSensitivity}
                                        onChange={(e) => updateConfig({ beatSensitivity: parseFloat(e.target.value) })}
                                        className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                    />
                                </div>
                            )}
                        </div>
                    )}

                    {config.style === 'animated_popup' && (
                        <div className="p-4 bg-purple-900/20 rounded-lg border border-purple-500/30 space-y-3">
                            <div className="flex items-center space-x-2">
                                <Zap className="w-4 h-4 text-purple-400" />
                                <span className="text-white font-semibold text-sm">Animation Settings</span>
                            </div>

                            <div>
                                <label className="text-sm text-gray-400 block mb-1">Animation Type</label>
                                <select
                                    value={config.animationType}
                                    onChange={(e) => updateConfig({ animationType: e.target.value })}
                                    className="w-full px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
                                >
                                    <option value="pop">Pop</option>
                                    <option value="zoom">Zoom</option>
                                    <option value="slide">Slide</option>
                                    <option value="fade">Fade</option>
                                    <option value="bounce">Bounce</option>
                                </select>
                            </div>

                            <div>
                                <label className="text-sm text-gray-400 block mb-1">
                                    Animation Intensity: {config.animationIntensity.toFixed(1)}x
                                </label>
                                <input
                                    type="range"
                                    min="0.5"
                                    max="2.0"
                                    step="0.1"
                                    value={config.animationIntensity}
                                    onChange={(e) => updateConfig({ animationIntensity: parseFloat(e.target.value) })}
                                    className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                />
                            </div>
                        </div>
                    )}

                    {config.style === 'bold_hook' && (
                        <div className="p-4 bg-purple-900/20 rounded-lg border border-purple-500/30 space-y-3">
                            <div className="flex items-center space-x-2">
                                <span className="text-xl">🔥</span>
                                <span className="text-white font-semibold text-sm">Hook Settings</span>
                            </div>

                            <div>
                                <label className="text-sm text-gray-400 block mb-1">
                                    Hook Duration: {config.hookDuration.toFixed(1)}s
                                </label>
                                <input
                                    type="range"
                                    min="2.0"
                                    max="10.0"
                                    step="0.5"
                                    value={config.hookDuration}
                                    onChange={(e) => updateConfig({ hookDuration: parseFloat(e.target.value) })}
                                    className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                />
                            </div>

                            <div>
                                <label className="text-sm text-gray-400 block mb-1">
                                    Hook Font Scale: {config.hookFontScale.toFixed(1)}x
                                </label>
                                <input
                                    type="range"
                                    min="1.2"
                                    max="3.0"
                                    step="0.1"
                                    value={config.hookFontScale}
                                    onChange={(e) => updateConfig({ hookFontScale: parseFloat(e.target.value) })}
                                    className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                />
                            </div>
                        </div>
                    )}

                    {/* Advanced Settings Toggle */}
                    <button
                        onClick={() => setShowAdvanced(!showAdvanced)}
                        className="w-full py-2 px-4 bg-gray-800 hover:bg-gray-700 rounded-lg text-white text-sm font-semibold transition-colors"
                    >
                        {showAdvanced ? '▼' : '▶'} Advanced Settings
                    </button>

                    {showAdvanced && (
                        <>
                            {/* Font Size */}
                            <div className="space-y-2">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center space-x-2">
                                        <Type className="w-5 h-5 text-purple-400" />
                                        <span className="text-white font-semibold">Font Size</span>
                                    </div>
                                    <span className="text-purple-400 font-bold">{config.fontSize}px</span>
                                </div>
                                <input
                                    type="range"
                                    min="8"
                                    max="120"
                                    value={config.fontSize}
                                    onChange={(e) => updateConfig({ fontSize: parseInt(e.target.value) })}
                                    className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                />
                            </div>

                            {/* Font Family */}
                            <div className="space-y-2">
                                <label className="text-white font-semibold block">Font Family</label>
                                <select
                                    value={config.fontFamily}
                                    onChange={(e) => updateConfig({ fontFamily: e.target.value })}
                                    className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                                >
                                    <option value="Arial">Arial</option>
                                    <option value="Arial Bold">Arial Bold</option>
                                    <option value="Impact">Impact</option>
                                    <option value="Montserrat">Montserrat</option>
                                </select>
                            </div>

                            {/* Position */}
                            <div className="space-y-2">
                                <div className="flex items-center space-x-2 mb-2">
                                    <MapPin className="w-5 h-5 text-purple-400" />
                                    <span className="text-white font-semibold">Position</span>
                                </div>
                                <div className="grid grid-cols-4 gap-2">
                                    {['top', 'center', 'bottom', 'custom'].map((pos) => (
                                        <button
                                            key={pos}
                                            onClick={() => updateConfig({ position: pos })}
                                            className={`py-2 px-3 rounded-lg font-semibold capitalize transition-all ${config.position === pos
                                                    ? 'bg-purple-600 text-white'
                                                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                                                }`}
                                        >
                                            {pos}
                                        </button>
                                    ))}
                                </div>
                            </div>

                            {/* Colors */}
                            <div className="space-y-3">
                                <div className="flex items-center space-x-2">
                                    <Palette className="w-5 h-5 text-purple-400" />
                                    <span className="text-white font-semibold">Colors</span>
                                </div>

                                <div className="grid grid-cols-2 gap-3">
                                    <div>
                                        <label className="text-sm text-gray-400 block mb-1">Text Color</label>
                                        <input
                                            type="color"
                                            value={config.textColor.startsWith('#') ? config.textColor : '#ffffff'}
                                            onChange={(e) => updateConfig({ textColor: e.target.value })}
                                            className="w-full h-10 rounded cursor-pointer bg-gray-800 border border-gray-700"
                                        />
                                    </div>

                                    <div>
                                        <label className="text-sm text-gray-400 block mb-1">Outline Color</label>
                                        <input
                                            type="color"
                                            value={config.outlineColor.startsWith('#') ? config.outlineColor : '#000000'}
                                            onChange={(e) => updateConfig({ outlineColor: e.target.value })}
                                            className="w-full h-10 rounded cursor-pointer bg-gray-800 border border-gray-700"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="text-sm text-gray-400 block mb-1">
                                        Outline Width: {config.outlineWidth}px
                                    </label>
                                    <input
                                        type="range"
                                        min="0"
                                        max="10"
                                        value={config.outlineWidth}
                                        onChange={(e) => updateConfig({ outlineWidth: parseInt(e.target.value) })}
                                        className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-600"
                                    />
                                </div>
                            </div>

                            {/* Language */}
                            <div className="space-y-2">
                                <div className="flex items-center space-x-2">
                                    <Globe className="w-5 h-5 text-purple-400" />
                                    <span className="text-white font-semibold">Language</span>
                                </div>
                                <select
                                    value={config.language}
                                    onChange={(e) => updateConfig({ language: e.target.value })}
                                    className="w-full px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                                >
                                    <option value="en">English</option>
                                    <option value="es">Spanish</option>
                                    <option value="fr">French</option>
                                    <option value="de">German</option>
                                    <option value="it">Italian</option>
                                    <option value="pt">Portuguese</option>
                                    <option value="hi">Hindi</option>
                                    <option value="ja">Japanese</option>
                                    <option value="ko">Korean</option>
                                    <option value="zh">Chinese</option>
                                    <option value="ar">Arabic</option>
                                    <option value="ru">Russian</option>
                                </select>
                            </div>
                        </>
                    )}
                </>
            )}
        </div>
    );
};

export default SubtitleCustomizer;
