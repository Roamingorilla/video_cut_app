import { useState } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import { useAuth } from '../contexts/AuthContext';
import { Video, Mail, Lock, Chrome } from 'lucide-react';
import toast from 'react-hot-toast';
import Link from 'next/link';

export default function SignIn() {
    const router = useRouter();
    const { signIn, signUp, signInWithGoogle, user } = useAuth();
    const [isSignUp, setIsSignUp] = useState(false);
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);

    // Redirect if already signed in
    if (user) {
        router.push('/');
        return null;
    }

    const handleEmailAuth = async (e: React.FormEvent) => {
        e.preventDefault();

        if (!email || !password) {
            toast.error('Please fill in all fields');
            return;
        }

        if (password.length < 6) {
            toast.error('Password must be at least 6 characters');
            return;
        }

        try {
            setLoading(true);
            if (isSignUp) {
                await signUp(email, password);
                toast.success('Account created successfully! 🎉');
            } else {
                await signIn(email, password);
                toast.success('Welcome back! 👋');
            }
            router.push('/');
        } catch (error: any) {
            console.error('Auth error:', error);
            if (error.code === 'auth/email-already-in-use') {
                toast.error('Email already in use');
            } else if (error.code === 'auth/wrong-password') {
                toast.error('Invalid email or password');
            } else if (error.code === 'auth/user-not-found') {
                toast.error('No account found with this email');
            } else if (error.code === 'auth/invalid-email') {
                toast.error('Invalid email address');
            } else {
                toast.error(error.message || 'Authentication failed');
            }
        } finally {
            setLoading(false);
        }
    };

    const handleGoogleSignIn = async () => {
        try {
            setLoading(true);
            await signInWithGoogle();
            toast.success('Welcome! 🎉');
            router.push('/');
        } catch (error: any) {
            console.error('Google sign-in error:', error);
            toast.error(error.message || 'Google sign-in failed');
        } finally {
            setLoading(false);
        }
    };

    return (
        <>
            <Head>
                <title>{isSignUp ? 'Sign Up' : 'Sign In'} - YouTube Shorts Generator</title>
            </Head>

            <div className="min-h-screen bg-gradient-to-br from-black via-gray-900 to-black flex items-center justify-center px-4 py-12">
                {/* Background decoration */}
                <div className="absolute inset-0 overflow-hidden pointer-events-none">
                    <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-purple-600/10 rounded-full blur-3xl"></div>
                    <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl"></div>
                </div>

                <div className="relative w-full max-w-md">
                    {/* Logo */}
                    <Link href="/">
                        <div className="flex items-center justify-center space-x-2 mb-8 cursor-pointer group">
                            <Video className="w-10 h-10 text-purple-400 group-hover:scale-110 transition-transform" />
                            <h1 className="text-3xl font-bold text-white">Shorts Generator</h1>
                        </div>
                    </Link>

                    {/* Sign In Card */}
                    <div className="glass-dark p-8 rounded-2xl shadow-2xl shadow-purple-500/20 border border-purple-500/30">
                        <h2 className="text-3xl font-bold text-white mb-2 text-center">
                            {isSignUp ? 'Create Account' : 'Welcome Back'}
                        </h2>
                        <p className="text-gray-400 text-center mb-8">
                            {isSignUp
                                ? 'Start creating viral shorts today'
                                : 'Sign in to continue creating shorts'}
                        </p>

                        {/* Google Sign In */}
                        <button
                            onClick={handleGoogleSignIn}
                            disabled={loading}
                            className="w-full bg-white text-gray-900 font-semibold py-3 px-6 rounded-xl flex items-center justify-center space-x-3 hover:bg-gray-100 transition-all duration-200 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed mb-6"
                        >
                            <Chrome className="w-5 h-5" />
                            <span>Continue with Google</span>
                        </button>

                        {/* Divider */}
                        <div className="relative mb-6">
                            <div className="absolute inset-0 flex items-center">
                                <div className="w-full border-t border-gray-700"></div>
                            </div>
                            <div className="relative flex justify-center text-sm">
                                <span className="px-4 bg-gray-900 text-gray-400">Or continue with email</span>
                            </div>
                        </div>

                        {/* Email/Password Form */}
                        <form onSubmit={handleEmailAuth} className="space-y-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    Email
                                </label>
                                <div className="relative">
                                    <Mail className="absolute left-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                                    <input
                                        type="email"
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                        placeholder="you@example.com"
                                        className="w-full pl-12 pr-4 py-3 rounded-xl bg-gray-800/50 border border-gray-700 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                                        disabled={loading}
                                    />
                                </div>
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    Password
                                </label>
                                <div className="relative">
                                    <Lock className="absolute left-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                                    <input
                                        type="password"
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        placeholder="••••••••"
                                        className="w-full pl-12 pr-4 py-3 rounded-xl bg-gray-800/50 border border-gray-700 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                                        disabled={loading}
                                    />
                                </div>
                            </div>

                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                {loading ? 'Please wait...' : isSignUp ? 'Create Account' : 'Sign In'}
                            </button>
                        </form>

                        {/* Toggle Sign Up/Sign In */}
                        <div className="mt-6 text-center">
                            <button
                                onClick={() => setIsSignUp(!isSignUp)}
                                className="text-gray-400 hover:text-purple-400 transition-colors"
                                disabled={loading}
                            >
                                {isSignUp ? (
                                    <>
                                        Already have an account?{' '}
                                        <span className="text-purple-400 font-semibold">Sign In</span>
                                    </>
                                ) : (
                                    <>
                                        Don't have an account?{' '}
                                        <span className="text-purple-400 font-semibold">Sign Up</span>
                                    </>
                                )}
                            </button>
                        </div>
                    </div>

                    {/* Footer */}
                    <p className="text-center text-gray-500 text-sm mt-8">
                        By signing in, you agree to our Terms of Service and Privacy Policy
                    </p>
                </div>
            </div>
        </>
    );
}
