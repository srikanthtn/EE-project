import React, { useState, useCallback, useMemo } from 'react';

// --- CONFIGURATION ---
// IMPORTANT: Set the base URL for your FastAPI backend here.
// Since your backend uses /api/analyze for JSON, we use that path.
// If running on the same host, use a relative path like '/api/analyze'.
const BASE_API_URL = 'http://localhost:8000';

// Utility component for the Loading Spinner
const LoadingSpinner = () => (
    <div className="flex flex-col items-center justify-center p-8 bg-indigo-50 rounded-xl border border-indigo-200">
        <svg className="animate-spin h-8 w-8 text-primary-indigo mx-auto mb-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        <p className="text-lg font-semibold text-indigo-800">Processing analysis, please wait...</p>
    </div>
);

// Component to display an error message
const ErrorView = ({ errorMessage, reset }) => (
    <div className="w-full max-w-xl bg-white rounded-xl shadow-2xl p-8 md:p-10 border border-red-300">
        <div className="text-center">
            <svg className="w-16 h-16 text-red-500 mx-auto mb-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.332 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <h1 className="text-2xl font-bold text-red-700 mb-4">Analysis Failed</h1>
            <p className="text-gray-600 mb-6">An unexpected error occurred during the fraud analysis process.</p>
            <div className="p-4 bg-red-50 rounded-lg text-left border border-red-200">
                <p className="font-mono text-sm text-red-800 break-words">{errorMessage}</p>
            </div>
            <div className="mt-6">
                <button onClick={reset} className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-primary-indigo hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-indigo transition duration-150">
                    Go Back to Home
                </button>
            </div>
        </div>
    </div>
);


// Component for the main input form
const InputForm = ({ onAnalyze }) => {
    const [formData, setFormData] = useState({
        pharmacy_name: '',
        pbm_name: '',
        address: '',
    });

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        onAnalyze(formData);
    };

    return (
        <div className="w-full max-w-lg bg-white rounded-xl shadow-2xl p-8 md:p-10 border border-gray-100">
            <header className="text-center mb-8">
                <h1 className="text-3xl font-extrabold text-gray-900 mb-2">
                    Fraud Detection Platform
                </h1>
                <p className="text-gray-500">Analyze a pharmacy for potential risk factors.</p>
            </header>

            <form onSubmit={handleSubmit}>
                <div className="mb-5">
                    <label htmlFor="pharmacy_name" className="block text-sm font-medium text-gray-700 mb-1">
                        Pharmacy Name <span className="text-red-500">*</span>
                    </label>
                    <input type="text" name="pharmacy_name" id="pharmacy_name" required
                           value={formData.pharmacy_name} onChange={handleChange}
                           placeholder="e.g., City Discount Pharmacy"
                           className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-primary-indigo focus:border-primary-indigo shadow-sm transition duration-150" />
                </div>

                <div className="mb-5">
                    <label htmlFor="pbm_name" className="block text-sm font-medium text-gray-700 mb-1">
                        PBM Name (Optional)
                    </label>
                    <input type="text" name="pbm_name" id="pbm_name"
                           value={formData.pbm_name} onChange={handleChange}
                           placeholder="e.g., Express Scripts or OptumRx"
                           className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-primary-indigo focus:border-primary-indigo shadow-sm transition duration-150" />
                </div>

                <div className="mb-6">
                    <label htmlFor="address" className="block text-sm font-medium text-gray-700 mb-1">
                        Address (Optional)
                    </label>
                    <input type="text" name="address" id="address"
                           value={formData.address} onChange={handleChange}
                           placeholder="e.g., 123 Main St, Anytown, CA 90210"
                           className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-primary-indigo focus:border-primary-indigo shadow-sm transition duration-150" />
                </div>

                <button type="submit"
                        className="w-full flex items-center justify-center px-6 py-3 border border-transparent text-base font-semibold rounded-lg shadow-lg text-white bg-primary-indigo hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-indigo transition duration-200 ease-in-out">
                    Analyze Pharmacy
                </button>
            </form>
        </div>
    );
};

// Component to display the analysis results
const AnalysisResult = ({ data, reset, inputData }) => {
    if (!data || !data.pharmacy_summary || !data.validation_checks) {
        return <ErrorView errorMessage="Invalid or incomplete data received from API." reset={reset} />;
    }

    const { anomaly_level, score } = data.pharmacy_summary;
    const validationChecks = data.validation_checks;
    const mapUrl = data.google_map_url || '';
    const hasMap = !!mapUrl;

    const { levelColor, borderColor, riskIcon } = useMemo(() => {
        let levelColor = 'bg-green-100 text-green-800';
        let borderColor = 'border-green-400';
        let riskIcon = 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z'; // Check

        if (anomaly_level === 'Medium') {
            levelColor = 'bg-yellow-100 text-yellow-800';
            borderColor = 'border-yellow-400';
            riskIcon = 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.332 16c-.77 1.333.192 3 1.732 3z'; // Warning
        } else if (anomaly_level === 'High') {
            levelColor = 'bg-red-100 text-red-800';
            borderColor = 'border-red-400';
            riskIcon = 'M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z'; // Cross
        }
        return { levelColor, borderColor, riskIcon };
    }, [anomaly_level]);

    const getCheckStyle = (status) => {
        switch (status) {
            case 'Fail': return { color: 'text-red-600 bg-red-50', icon: 'M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z' };
            case 'Warning': return { color: 'text-yellow-600 bg-yellow-50', icon: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.332 16c-.77 1.333.192 3 1.732 3z' };
            case 'Pass':
            default: return { color: 'text-green-600 bg-green-50', icon: 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z' };
        }
    };

    return (
        <div className="max-w-4xl mx-auto bg-white rounded-xl shadow-2xl p-6 md:p-10 border border-gray-100">
            {/* Header and Summary */}
            <header className="mb-8 border-b pb-4">
                <h1 className="text-3xl font-extrabold text-gray-900 mb-1 flex items-center">
                    <button onClick={reset} className="text-primary-indigo hover:text-indigo-700 mr-2 text-2xl" title="Go back">
                        &larr;
                    </button>
                    Analysis for {inputData.pharmacy_name}
                </h1>
                <p className="text-gray-500">
                    {inputData.pbm_name && `PBM: ${inputData.pbm_name}`}
                    {inputData.pbm_name && inputData.address && ' • '}
                    Address: {inputData.address || 'Not provided'}
                </p>
            </header>

            {/* Risk Score Card & Map */}
            <div className={`grid grid-cols-1 gap-6 mb-10 ${hasMap ? 'md:grid-cols-3' : 'md:grid-cols-1'}`}>
                {/* Risk Card */}
                <div className={`${hasMap ? 'md:col-span-2' : 'md:col-span-1'} p-6 rounded-xl border-2 ${borderColor} shadow-md bg-white`}>
                    <div className="flex items-center justify-between">
                        <h2 className="text-xl font-bold text-gray-900">Overall Anomaly Level</h2>
                        <span className={`px-3 py-1.5 rounded-full font-semibold text-sm ${levelColor}`}>
                            {anomaly_level}
                        </span>
                    </div>
                    <div className="mt-4">
                        <p className="text-gray-600 mb-2">Fraud Risk Score (0-100):</p>
                        <div className="flex items-center space-x-4">
                            <div className="w-full bg-gray-200 rounded-full h-2.5">
                                <div className="h-2.5 rounded-full"
                                     style={{ 
                                         width: `${score}%`, 
                                         backgroundColor: anomaly_level === 'High' ? '#EF4444' : (anomaly_level === 'Medium' ? '#F59E0B' : '#10B981') 
                                     }}>
                                </div>
                            </div>
                            <span className="text-lg font-bold text-gray-900">{score}</span>
                        </div>
                    </div>
                </div>

                {/* Google Maps Embed */}
                {hasMap && (
                    <div className="md:col-span-1">
                        <h2 className="text-lg font-semibold text-gray-900 mb-2">Location Map</h2>
                        <div className="rounded-xl overflow-hidden shadow-md">
                            <iframe width="100%" height="200" loading="lazy" allowFullScreen
                                src={mapUrl}
                                title="Google Maps Location"
                                className="border-0">
                            </iframe>
                        </div>
                    </div>
                )}
            </div>

            {/* Detailed Validation Checks */}
            <section className="mb-8">
                <h2 className="text-2xl font-bold text-gray-900 border-b pb-2 mb-4">Detailed Validation Checks</h2>
                <div className="space-y-4">
                    {Object.entries(validationChecks).map(([key, check]) => {
                        const { color, icon } = getCheckStyle(check.status);
                        const displayKey = key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

                        return (
                            <div key={key} className={`flex items-start p-4 rounded-xl ${color} shadow-sm`}>
                                <div className="flex-shrink-0 mr-4">
                                     <svg className="h-6 w-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d={icon} />
                                    </svg>
                                </div>
                                <div className="flex-grow">
                                    <p className="text-lg font-semibold text-gray-800">{displayKey}</p>
                                    <p className="text-sm text-gray-600 mt-1">{check.reason}</p>
                                </div>
                                <span className={`font-bold text-sm ml-4 uppercase ${color.split(' ')[0]}`}>
                                    {check.status}
                                </span>
                            </div>
                        );
                    })}
                </div>
            </section>

            {/* Back Button */}
            <div className="mt-8 pt-4 border-t text-center">
                <button onClick={reset} className="text-primary-indigo hover:text-indigo-700 font-medium transition duration-150">
                    &larr; Perform a New Analysis
                </button>
            </div>
        </div>
    );
};


// Main App Component
const App = () => {
    const [view, setView] = useState('form'); // 'form', 'loading', 'result', 'error'
    const [resultData, setResultData] = useState(null);
    const [inputData, setInputData] = useState(null);
    const [errorMessage, setErrorMessage] = useState('');

    const resetView = useCallback(() => {
        setView('form');
        setResultData(null);
        setInputData(null);
        setErrorMessage('');
    }, []);

    const handleAnalysis = useCallback(async (data) => {
        setInputData(data);
        setView('loading');
        setErrorMessage('');

        const retryMax = 3;
        let lastError = null;

        for (let i = 0; i < retryMax; i++) {
            try {
                const response = await fetch(BASE_API_URL, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data),
                });

                if (!response.ok) {
                    const errorText = await response.text();
                    throw new Error(`HTTP error ${response.status}: ${errorText}`);
                }

                const result = await response.json();
                setResultData(result);
                setView('result');
                return; // Success, exit function
            } catch (error) {
                lastError = error;
                // Exponential backoff
                const delay = Math.pow(2, i) * 1000;
                if (i < retryMax - 1) {
                    await new Promise(resolve => setTimeout(resolve, delay));
                }
            }
        }

        // Failed all retries
        console.error('API Analysis failed after multiple retries:', lastError);
        setErrorMessage(`Failed to connect or receive valid data from the API. ${lastError ? lastError.message : 'Unknown error.'}`);
        setView('error');

    }, []);

    let content;
    switch (view) {
        case 'loading':
            content = <LoadingSpinner />;
            break;
        case 'result':
            content = <AnalysisResult data={resultData} reset={resetView} inputData={inputData} />;
            break;
        case 'error':
            content = <ErrorView errorMessage={errorMessage} reset={resetView} />;
            break;
        case 'form':
        default:
            content = <InputForm onAnalyze={handleAnalysis} />;
            break;
    }

    return (
        <div className="bg-gray-50 min-h-screen flex items-center justify-center p-4 font-sans">
             {/* Tailwind Configuration - Included here as this is a single file mandate */}
            <style jsx="true">{`
                @import url('https://fonts.googleapis.com/css2?family=Inter:wght@100..900&display=swap');
                :root {
                    --primary-indigo: #4F46E5;
                }
                .text-primary-indigo { color: var(--primary-indigo); }
                .bg-primary-indigo { background-color: var(--primary-indigo); }
                .hover\\:bg-indigo-700:hover { background-color: #4338CA; }
                .focus\\:ring-primary-indigo:focus { --tw-ring-color: var(--primary-indigo); }
            `}</style>
            {content}
        </div>
    );
};

export default App;
