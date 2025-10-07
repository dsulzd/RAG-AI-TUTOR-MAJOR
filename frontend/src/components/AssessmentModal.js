import React, { useState, useEffect } from 'react';

function AssessmentCard({ assessment, messageId, savedResponse, onSubmit }) {
  const [selectedAnswer, setSelectedAnswer] = useState(
    (savedResponse && savedResponse.selectedAnswer) || null
  );
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState((savedResponse && savedResponse.result) || null);
  const [skipped, setSkipped] = useState((savedResponse && savedResponse.skipped) || false);

  // If there's a saved response, restore it
  useEffect(() => {
    if (savedResponse) {
      setSelectedAnswer(savedResponse.selectedAnswer);
      setResult(savedResponse.result);
      setSkipped(savedResponse.skipped);
    }
  }, [savedResponse]);

  const handleSubmit = async () => {
    if (selectedAnswer === null) return;

    setLoading(true);
    try {
      const response = await onSubmit(messageId, selectedAnswer);
      setResult(response);
    } catch (error) {
      alert('Failed to submit answer. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSkip = () => {
    setSkipped(true);
    onSubmit(messageId, null, true); // Save skip state
  };

  // If skipped, show a collapsed state
  if (skipped) {
    return (
      <div className="mt-3 p-3 bg-gray-50 border border-gray-200 rounded-lg">
        <p className="text-sm text-gray-600 italic">Assessment skipped</p>
      </div>
    );
  }

  return (
    <div className="mt-3 bg-gradient-to-br from-blue-50 to-indigo-50 border-2 border-indigo-200 rounded-xl shadow-md">
      {/* Header */}
      <div className="bg-gradient-to-r from-indigo-600 to-indigo-700 px-4 py-3 rounded-t-xl">
        <h3 className="text-base font-bold text-white flex items-center">
          <span className="mr-2">📝</span>
          Quick Comprehension Check
        </h3>
      </div>

      {/* Content */}
      <div className="p-4">
        {!result ? (
          <>
            {/* Question */}
            <div className="mb-4">
              <p className="text-base text-gray-800 font-medium mb-3">
                {assessment.question}
              </p>
            </div>

            {/* Options */}
            <div className="space-y-2 mb-4">
              {assessment.options.map((option, index) => (
                <button
                  key={index}
                  onClick={() => setSelectedAnswer(index)}
                  disabled={loading}
                  className={`w-full text-left p-3 rounded-lg border-2 transition-all ${
                    selectedAnswer === index
                      ? 'border-indigo-600 bg-indigo-50'
                      : 'border-gray-200 hover:border-indigo-300 bg-white'
                  } ${loading ? 'cursor-not-allowed opacity-60' : ''}`}
                >
                  <div className="flex items-start">
                    <span className={`flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center font-semibold text-xs mr-2 ${
                      selectedAnswer === index
                        ? 'bg-indigo-600 text-white'
                        : 'bg-gray-200 text-gray-700'
                    }`}>
                      {String.fromCharCode(65 + index)}
                    </span>
                    <span className="flex-1 pt-1 text-sm">{option}</span>
                  </div>
                </button>
              ))}
            </div>

            {/* Actions */}
            <div className="flex justify-end space-x-2">
              <button
                onClick={handleSkip}
                disabled={loading}
                className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors disabled:cursor-not-allowed"
              >
                Skip
              </button>
              <button
                onClick={handleSubmit}
                disabled={selectedAnswer === null || loading}
                className="px-4 py-2 text-sm bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {loading ? 'Submitting...' : 'Submit Answer'}
              </button>
            </div>
          </>
        ) : (
          <>
            {/* Result */}
            <div className={`mb-4 p-3 rounded-lg ${
              result.is_correct ? 'bg-green-50 border-2 border-green-200' : 'bg-red-50 border-2 border-red-200'
            }`}>
              <div className="flex items-start">
                <span className="text-3xl mr-3">
                  {result.is_correct ? '✅' : '❌'}
                </span>
                <div>
                  <p className={`text-base font-bold mb-1 ${
                    result.is_correct ? 'text-green-800' : 'text-red-800'
                  }`}>
                    {result.feedback}
                  </p>
                  {!result.is_correct && (
                    <p className="text-sm text-gray-700">
                      {result.explanation}
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Show correct answer */}
            <div className="mb-3">
              <p className="text-xs text-gray-600 mb-2">Your answer:</p>
              <div className="p-2 rounded-lg bg-gray-50 border border-gray-200 mb-2">
                <span className="text-sm font-medium">
                  {String.fromCharCode(65 + selectedAnswer)}: {assessment.options[selectedAnswer]}
                </span>
              </div>
              
              {!result.is_correct && (
                <>
                  <p className="text-xs text-gray-600 mb-2">Correct answer:</p>
                  <div className="p-2 rounded-lg bg-green-50 border border-green-200">
                    <span className="text-sm font-medium text-green-800">
                      {String.fromCharCode(65 + result.correct_answer)}: {assessment.options[result.correct_answer]}
                    </span>
                  </div>
                </>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default AssessmentCard;
