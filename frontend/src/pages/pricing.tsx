import { useState } from 'react';
import Head from 'next/head';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { useAuth } from '../contexts/AuthContext';
import { useTokens } from '../contexts/TokenContext';
import { Video, Check, Zap, Crown, Sparkles, Star } from 'lucide-react';

const plans = [
    {
        name: 'Free',
        price: '$0',
        period: 'forever',
        tokens: '60 tokens/month',
        description: 'Perfect for trying out the platform',
        features: [
            '60 free tokens per month',
            'Up to 3 shorts per video',
            'Basic AI clip selection',
            'Auto-captions with emojis',
            '720p output quality',
            'Community support',
        ],
        cta: 'Get Started',
        popular: false,
        gradient: 'from-gray-700 to-gray-800',
    },
    {
        name: 'Basic',
        price: '$9.99',
        period: 'per month',
        tokens: '500 tokens/month',
        description: 'Great for casual creators',
        features: [
            '500 tokens per month',
            'Up to 5 shorts per video',
            'Advanced AI clip selection',
            'Viral-style captions',
            '1080p output quality',
            'Face tracking & smart crop',
            'Priority processing',
            'Email support',
        ],
        cta: 'Upgrade to Basic',
        popular: false,
        gradient: 'from-purple-600 to-purple-700',
    },
    {
        name: 'Pro',
        price: '$29.99',
        period: 'per month',
        tokens: '2000 tokens/month',
        description: 'For serious content creators',
        features: [
            '2000 tokens per month',
            'Unlimited shorts per video',
            'Premium AI algorithms',
            'Custom caption styles',
            '4K output quality',
            'Advanced face tracking',
            'Background music library',
            'Auto-thumbnail generation',
            'Batch processing',
            'Priority support',
        ],
        cta: 'Upgrade to Pro',
        popular: true,
        gradient: 'from-purple-500 to-pink-500',
    },
    {
        name: 'Enterprise',
        price: 'Custom',
        period: 'contact us',
        tokens: 'Unlimited tokens',
        description: 'For teams and agencies',
        features: [
            'Unlimited tokens',
            'Unlimited everything',
            'White-label solution',
            'Custom AI training',
            'API access',
            'Dedicated account manager',
            'Custom integrations',
            'SLA guarantee',
            '24/7 phone support',
        ],
        cta: 'Contact Sales',
        popular: false,
        gradient: 'from-yellow-500 to-orange-500',
    },
];

export default function Pricing() {
    const router = useRouter();
    const { user } = useAuth();
    const { subscriptionPlan } = useTokens();

    const handlePlanSelect = (planName: string) => {
        if (!user) {
            router.push('/signin');
            return;
        }

        if (planName === 'Enterprise') {
            window.location.href = 'mailto:sales@example.com?subject=Enterprise Plan Inquiry';
            return;
        }

        // TODO: Implement Stripe checkout
        alert(`Upgrading to ${planName} plan - Stripe integration coming soon!`);
    };

    return (
        <>
            <Head>
                <title>Pricing Plans - YouTube Shorts Generator</title>
            </Head>

            <div className="min-h-screen bg-gradient-to-br from-black via-gray-900 to-black">
                {/* Header */}
                <header className="glass-dark border-b border-purple-500/20">
                    <div className="container mx-auto px-4 py-4 flex items-center justify-between">
                        <Link href="/">
                            <div className="flex items-center space-x-2 cursor-pointer group">
                                <Video className="w-8 h-8 text-purple-400 group-hover:scale-110 transition-transform" />
                                <h1 className="text-2xl font-bold text-white">Shorts Generator</h1>
                            </div>
                        </Link>

                        <div className="flex items-center space-x-4">
                            {user ? (
                                <Link href="/">
                                    <button className="btn-ghost">Dashboard</button>
                                </Link>
                            ) : (
                                <Link href="/signin">
                                    <button className="btn-primary">Sign In</button>
                                </Link>
                            )}
                        </div>
                    </div>
                </header>

                {/* Main Content */}
                <main className="container mx-auto px-4 py-16">
                    {/* Hero Section */}
                    <div className="text-center mb-16 animate-fade-in">
                        <h2 className="text-5xl md:text-6xl font-bold text-white mb-4">
                            Choose Your
                            <span className="gradient-text block">Perfect Plan</span>
                        </h2>
                        <p className="text-xl text-gray-400 max-w-2xl mx-auto">
                            Start for free, upgrade as you grow. All plans include our core AI-powered features.
                        </p>
                    </div>

                    {/* Pricing Cards */}
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 max-w-7xl mx-auto mb-16">
                        {plans.map((plan, index) => (
                            <div
                                key={plan.name}
                                className={`relative rounded-2xl p-8 transition-all duration-300 hover:scale-105 ${plan.popular
                                    ? 'bg-gradient-to-br from-purple-600/20 to-pink-600/20 border-2 border-purple-500 shadow-2xl shadow-purple-500/50'
                                    : 'glass-dark border border-purple-500/30'
                                    } animate-fade-in`}
                                style={{ animationDelay: `${index * 100}ms` }}
                            >
                                {/* Popular Badge */}
                                {plan.popular && (
                                    <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
                                        <div className="bg-gradient-to-r from-purple-500 to-pink-500 text-white px-4 py-1 rounded-full text-sm font-bold flex items-center space-x-1">
                                            <Star className="w-4 h-4" />
                                            <span>MOST POPULAR</span>
                                        </div>
                                    </div>
                                )}

                                {/* Current Plan Badge */}
                                {user && subscriptionPlan && subscriptionPlan.toLowerCase() === plan.name.toLowerCase() && (
                                    <div className="absolute -top-4 right-4">
                                        <div className="bg-green-500 text-white px-3 py-1 rounded-full text-xs font-bold">
                                            CURRENT PLAN
                                        </div>
                                    </div>
                                )}

                                {/* Plan Icon */}
                                <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${plan.gradient} flex items-center justify-center mb-4`}>
                                    {plan.name === 'Free' && <Zap className="w-6 h-6 text-white" />}
                                    {plan.name === 'Basic' && <Sparkles className="w-6 h-6 text-white" />}
                                    {plan.name === 'Pro' && <Crown className="w-6 h-6 text-white" />}
                                    {plan.name === 'Enterprise' && <Star className="w-6 h-6 text-white" />}
                                </div>

                                {/* Plan Name */}
                                <h3 className="text-2xl font-bold text-white mb-2">{plan.name}</h3>
                                <p className="text-gray-400 text-sm mb-4">{plan.description}</p>

                                {/* Price */}
                                <div className="mb-6">
                                    <div className="flex items-baseline">
                                        <span className="text-4xl font-bold text-white">{plan.price}</span>
                                        {plan.period !== 'contact us' && (
                                            <span className="text-gray-400 ml-2">/{plan.period.split(' ')[1]}</span>
                                        )}
                                    </div>
                                    <p className="text-purple-400 text-sm font-semibold mt-1">{plan.tokens}</p>
                                </div>

                                {/* CTA Button */}
                                <button
                                    onClick={() => handlePlanSelect(plan.name)}
                                    disabled={!!(user && subscriptionPlan && subscriptionPlan.toLowerCase() === plan.name.toLowerCase())}
                                    className={`w-full py-3 px-6 rounded-xl font-bold transition-all duration-200 mb-6 ${plan.popular
                                        ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white hover:shadow-xl hover:shadow-purple-500/50 transform hover:scale-105'
                                        : 'bg-purple-500/20 text-purple-400 border-2 border-purple-500 hover:bg-purple-500/30'
                                        } disabled:opacity-50 disabled:cursor-not-allowed`}
                                >
                                    {user && subscriptionPlan && subscriptionPlan.toLowerCase() === plan.name.toLowerCase()
                                        ? 'Current Plan'
                                        : plan.cta}
                                </button>

                                {/* Features */}
                                <ul className="space-y-3">
                                    {plan.features.map((feature, idx) => (
                                        <li key={idx} className="flex items-start space-x-3">
                                            <Check className="w-5 h-5 text-purple-400 flex-shrink-0 mt-0.5" />
                                            <span className="text-gray-300 text-sm">{feature}</span>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        ))}
                    </div>

                    {/* FAQ Section */}
                    <div className="max-w-3xl mx-auto">
                        <h3 className="text-3xl font-bold text-white text-center mb-8">
                            Frequently Asked Questions
                        </h3>
                        <div className="space-y-4">
                            {[
                                {
                                    q: 'What are tokens?',
                                    a: 'Tokens are used to process videos. The cost depends on video length - typically 20 tokens for a 10-minute video.',
                                },
                                {
                                    q: 'Can I cancel anytime?',
                                    a: 'Yes! You can cancel your subscription at any time. Your plan will remain active until the end of your billing period.',
                                },
                                {
                                    q: 'What happens to unused tokens?',
                                    a: 'Unused tokens roll over to the next month for paid plans. Free plan tokens reset monthly.',
                                },
                                {
                                    q: 'Do you offer refunds?',
                                    a: 'We offer a 7-day money-back guarantee for all paid plans. No questions asked.',
                                },
                            ].map((faq, index) => (
                                <div key={index} className="glass-dark p-6 rounded-xl">
                                    <h4 className="text-lg font-bold text-white mb-2">{faq.q}</h4>
                                    <p className="text-gray-400">{faq.a}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                </main>
            </div>
        </>
    );
}
