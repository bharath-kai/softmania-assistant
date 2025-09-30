"use client"

import type React from "react"

import { useState, useRef, useEffect } from "react"

interface SupportingPassage {
  url: string
  title: string
  excerpt: string
}

interface Answer {
  text: string
  supporting_passages: SupportingPassage[]
  confidence_rule: string
}

interface QueryResponse {
  answers: Answer[]
  followup?: string
}

interface Message {
  id: string
  type: "user" | "assistant"
  content: string
  supporting_passages?: SupportingPassage[]
  timestamp: Date
}

interface InfoModal {
  isOpen: boolean
}

// Mock API function for demo purposes
const mockApiCall = async (query: string): Promise<QueryResponse> => {
  // Simulate API delay
  await new Promise((resolve) => setTimeout(resolve, 1000))

  // Mock responses based on query content
  const queryLower = query.toLowerCase()

  if (queryLower.includes("course") || queryLower.includes("training")) {
    return {
      answers: [
        {
          text: "Hey! I found some great course info on Splunk Administration Course: Learn Splunk administration fundamentals including installation, configuration, and user management. Check out https://splunk.softmania.in/courses/admin for all the details!\n\nSource: Splunk Administration Course — https://splunk.softmania.in/courses/admin",
          supporting_passages: [
            {
              url: "https://splunk.softmania.in/courses/admin",
              title: "Splunk Administration Course",
              excerpt:
                "Learn Splunk administration fundamentals including installation, configuration, and user management.",
            },
          ],
          confidence_rule: "High",
        },
      ],
      followup: "Want to know about course schedules or pricing?",
    }
  }

  if (queryLower.includes("lab") || queryLower.includes("hands")) {
    return {
      answers: [
        {
          text: "Awesome! I found lab information on Hands-on Splunk Labs: Practice with real Splunk environments in our guided lab sessions. Includes data ingestion, search optimization, and dashboard creation exercises — see https://splunk.softmania.in/labs for hands-on details!\n\nSource: Hands-on Splunk Labs — https://splunk.softmania.in/labs",
          supporting_passages: [
            {
              url: "https://splunk.softmania.in/labs",
              title: "Hands-on Splunk Labs",
              excerpt: "Practice with real Splunk environments in our guided lab sessions.",
            },
          ],
          confidence_rule: "High",
        },
      ],
      followup: "Interested in lab schedules or booking?",
    }
  }

  if (queryLower.includes("contact") || queryLower.includes("phone") || queryLower.includes("email")) {
    return {
      answers: [
        {
          text: "Hey! Here's the contact info from Contact SoftMania: Get in touch with our training experts. Phone: +1-555-0123, Email: info@softmania.in. Office hours: Monday-Friday 9AM-6PM EST — visit https://splunk.softmania.in/contact for more ways to reach them!\n\nSource: Contact SoftMania — https://splunk.softmania.in/contact",
          supporting_passages: [
            {
              url: "https://splunk.softmania.in/contact",
              title: "Contact SoftMania",
              excerpt: "Get in touch with our training experts. Phone: +1-555-0123, Email: info@softmania.in.",
            },
          ],
          confidence_rule: "High",
        },
      ],
      followup: "Need more contact information or office hours?",
    }
  }

  if (queryLower.includes("price") || queryLower.includes("cost") || queryLower.includes("fee")) {
    return {
      answers: [
        {
          text: "Hey! I found pricing info on Course Pricing: Our Splunk training courses start at $299 for basic administration and go up to $899 for advanced developer certification programs. Group discounts available for 3+ students — check https://splunk.softmania.in/pricing for complete pricing details!\n\nSource: Course Pricing — https://splunk.softmania.in/pricing",
          supporting_passages: [
            {
              url: "https://splunk.softmania.in/pricing",
              title: "Course Pricing",
              excerpt:
                "Our Splunk training courses start at $299 for basic administration and go up to $899 for advanced programs.",
            },
          ],
          confidence_rule: "High",
        },
      ],
      followup: "Want to know about payment methods or refund policy?",
    }
  }

  // Default response
  return {
    answers: [
      {
        text: "I'm sorry — I couldn't find that specific information on the SoftMania site. Would you like me to search for courses, labs, or contact info instead?",
        supporting_passages: [],
        confidence_rule: "Low",
      },
    ],
    followup: "Try asking about Splunk courses, training schedules, or contact information.",
  }
}

export default function SoftManiaAssistant() {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputValue, setInputValue] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [infoModal, setInfoModal] = useState<InfoModal>({ isOpen: false })
  const [sessionId] = useState(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // Focus input on load
    inputRef.current?.focus()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!inputValue.trim() || isLoading) return

    const userMessage: Message = {
      id: `user_${Date.now()}`,
      type: "user",
      content: inputValue.trim(),
      timestamp: new Date(),
    }

    setMessages((prev) => [...prev, userMessage])
    setInputValue("")
    setIsLoading(true)

    try {
      const response = await mockApiCall(userMessage.content)

      const answer = response.answers[0]
      const assistantMessage: Message = {
        id: `assistant_${Date.now()}`,
        type: "assistant",
        content: answer.text,
        supporting_passages: answer.supporting_passages,
        timestamp: new Date(),
      }

      setMessages((prev) => [...prev, assistantMessage])
    } catch (error) {
      console.error("Query failed:", error)

      const errorMessage: Message = {
        id: `error_${Date.now()}`,
        type: "assistant",
        content: "Sorry, I'm having trouble connecting right now. Please try again in a moment.",
        timestamp: new Date(),
      }

      setMessages((prev) => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleSuggestionClick = (suggestion: string) => {
    setInputValue(suggestion)
    inputRef.current?.focus()
  }

  const formatMessageContent = (content: string) => {
    // Split content by source citations
    const parts = content.split(/\n\nSource:/)
    const mainContent = parts[0]
    const sourceInfo = parts[1] ? `Source: ${parts[1]}` : ""

    return { mainContent, sourceInfo }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="absolute top-4 right-6 z-10">
        <a
          href="https://splunk.softmania.in"
          target="_blank"
          rel="noopener noreferrer"
          className="text-xl font-bold text-gray-800 hover:text-blue-600 transition-colors"
        >
          SoftMania
        </a>
      </header>

      {/* Info Button */}
      <button
        onClick={() => setInfoModal({ isOpen: true })}
        className="absolute top-4 left-6 z-10 w-8 h-8 bg-white rounded-full shadow-md flex items-center justify-center hover:shadow-lg transition-shadow"
        aria-label="Information about SoftMania Assistant"
      >
        <svg className="w-4 h-4 text-gray-600" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
            clipRule="evenodd"
          />
        </svg>
      </button>

      {/* Main Content */}
      <main className="flex-1 flex flex-col items-center justify-center px-4 py-8">
        <div className="w-full max-w-4xl mx-auto">
          {/* Initial State */}
          {messages.length === 0 && (
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-800 mb-4">SoftMania Assistant</h1>
              <p className="text-gray-600 mb-8">Ask me about Splunk courses, training schedules, labs, and more!</p>

              {/* Suggestion Pills */}
              <div className="flex flex-wrap justify-center gap-2 mb-8">
                {[
                  "What Splunk courses do you offer?",
                  "How do I enroll in training?",
                  "Do you provide hands-on labs?",
                  "What are your contact details?",
                ].map((suggestion, index) => (
                  <button
                    key={index}
                    onClick={() => handleSuggestionClick(suggestion)}
                    className="px-4 py-2 bg-white rounded-full shadow-sm hover:shadow-md transition-shadow text-sm text-gray-700 hover:text-blue-600"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Chat Messages */}
          {messages.length > 0 && (
            <div className="bg-white rounded-2xl shadow-lg mb-6 max-h-96 overflow-y-auto">
              <div className="p-6 space-y-4">
                {messages.map((message) => (
                  <div key={message.id} className={`flex ${message.type === "user" ? "justify-end" : "justify-start"}`}>
                    <div
                      className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
                        message.type === "user" ? "bg-blue-500 text-white" : "bg-gray-100 text-gray-800"
                      }`}
                    >
                      {message.type === "assistant" ? (
                        <div>
                          <div className="whitespace-pre-wrap">{formatMessageContent(message.content).mainContent}</div>

                          {/* Supporting Passages */}
                          {message.supporting_passages && message.supporting_passages.length > 0 && (
                            <div className="mt-3 pt-3 border-t border-gray-200">
                              <div className="text-xs text-gray-500 mb-2">Sources:</div>
                              {message.supporting_passages.map((passage, index) => (
                                <div key={index} className="mb-2">
                                  <a
                                    href={passage.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-xs text-blue-600 hover:text-blue-800 underline block"
                                  >
                                    {passage.title}
                                  </a>
                                </div>
                              ))}
                            </div>
                          )}

                          {formatMessageContent(message.content).sourceInfo && (
                            <div className="mt-2 pt-2 border-t border-gray-200 text-xs text-gray-500">
                              {formatMessageContent(message.content).sourceInfo}
                            </div>
                          )}
                        </div>
                      ) : (
                        <div className="whitespace-pre-wrap">{message.content}</div>
                      )}
                    </div>
                  </div>
                ))}

                {/* Loading indicator */}
                {isLoading && (
                  <div className="flex justify-start">
                    <div className="bg-gray-100 rounded-lg px-4 py-2">
                      <div className="flex space-x-1">
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                        <div
                          className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                          style={{ animationDelay: "0.1s" }}
                        ></div>
                        <div
                          className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                          style={{ animationDelay: "0.2s" }}
                        ></div>
                      </div>
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>
            </div>
          )}

          {/* Search Input */}
          <div className="bg-white rounded-2xl shadow-lg p-6">
            <form onSubmit={handleSubmit} className="flex gap-3">
              <input
                ref={inputRef}
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Ask about Splunk courses, labs, schedules..."
                className="flex-1 px-4 py-3 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={isLoading}
              />
              <button
                type="submit"
                disabled={isLoading || !inputValue.trim()}
                className="px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {isLoading ? (
                  <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    ></circle>
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    ></path>
                  </svg>
                ) : (
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
                    />
                  </svg>
                )}
              </button>
            </form>

            <div className="mt-3 text-xs text-gray-500 text-center">
              This assistant answers using information from SoftMania's site only.
            </div>
          </div>
        </div>
      </main>

      {/* Info Modal */}
      {infoModal.isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-md w-full p-6">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-semibold">How I Work</h3>
              <button onClick={() => setInfoModal({ isOpen: false })} className="text-gray-400 hover:text-gray-600">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="text-gray-600 space-y-3">
              <p>
                I'm the SoftMania Assistant, and I answer questions using information only from{" "}
                <strong>splunk.softmania.in</strong>.
              </p>
              <p>I can help you with:</p>
              <ul className="list-disc list-inside space-y-1 text-sm">
                <li>Splunk course information and schedules</li>
                <li>Training programs and certifications</li>
                <li>Hands-on lab details</li>
                <li>Enrollment and contact information</li>
              </ul>
              <p className="text-sm">
                Every answer I provide includes source links so you can verify the information directly on the SoftMania
                website.
              </p>
              <div className="mt-4 p-3 bg-blue-50 rounded-lg">
                <p className="text-sm text-blue-800">
                  <strong>Note:</strong> This is a demo version with mock responses. The full system includes a web
                  crawler, search engine, and Docker deployment as shown in the backend code files.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
