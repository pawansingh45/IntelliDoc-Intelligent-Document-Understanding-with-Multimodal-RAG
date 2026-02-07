"use client"

import { useState, useRef, useEffect } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Send, Sparkles, Loader2, MessageSquare } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ChatMessage } from "@/components/ChatMessage"

interface Citation {
    document_id: string
    document_name: string
    page_number: number
    chunk_text: string
    relevance_score: number
}

interface Message {
    id: string
    role: "user" | "assistant"
    content: string
    timestamp: Date
    citations?: Citation[]
    isStreaming?: boolean
}

interface ChatInterfaceProps {
    onSendMessage: (message: string) => Promise<{
        answer: string
        citations: Citation[]
        confidence: number
    }>
    isLoading?: boolean
    hasDocuments: boolean
}

export function ChatInterface({ onSendMessage, hasDocuments }: ChatInterfaceProps) {
    const [messages, setMessages] = useState<Message[]>([])
    const [input, setInput] = useState("")
    const [isSending, setIsSending] = useState(false)
    const scrollRef = useRef<HTMLDivElement>(null)
    const inputRef = useRef<HTMLInputElement>(null)

    // Auto-scroll to bottom
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight
        }
    }, [messages])

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()

        if (!input.trim() || isSending) return

        const userMessage: Message = {
            id: `user-${Date.now()}`,
            role: "user",
            content: input.trim(),
            timestamp: new Date(),
        }

        setMessages(prev => [...prev, userMessage])
        setInput("")
        setIsSending(true)

        // Add streaming placeholder
        const assistantId = `assistant-${Date.now()}`
        setMessages(prev => [...prev, {
            id: assistantId,
            role: "assistant",
            content: "",
            timestamp: new Date(),
            isStreaming: true,
        }])

        try {
            const response = await onSendMessage(userMessage.content)

            // Update with actual response
            setMessages(prev => prev.map(m =>
                m.id === assistantId
                    ? {
                        ...m,
                        content: response.answer,
                        citations: response.citations,
                        isStreaming: false,
                    }
                    : m
            ))
        } catch {
            setMessages(prev => prev.map(m =>
                m.id === assistantId
                    ? {
                        ...m,
                        content: "Sorry, I encountered an error processing your request. Please try again.",
                        isStreaming: false,
                    }
                    : m
            ))
        } finally {
            setIsSending(false)
            inputRef.current?.focus()
        }
    }

    return (
        <Card className="h-full flex flex-col">
            <CardHeader className="pb-3 border-b border-slate-200 dark:border-slate-700">
                <CardTitle className="flex items-center gap-2">
                    <MessageSquare className="h-5 w-5 text-violet-500" />
                    Chat with Documents
                </CardTitle>
            </CardHeader>

            <CardContent className="flex-1 flex flex-col p-0 min-h-0">
                {/* Messages Area */}
                <div
                    ref={scrollRef}
                    className="flex-1 overflow-y-auto p-4 scroll-smooth"
                >
                    {messages.length === 0 ? (
                        <div className="h-full flex flex-col items-center justify-center text-center py-12">
                            <motion.div
                                initial={{ scale: 0.8, opacity: 0 }}
                                animate={{ scale: 1, opacity: 1 }}
                                transition={{ duration: 0.5 }}
                                className="relative"
                            >
                                <div className="absolute inset-0 bg-gradient-to-r from-violet-500 to-indigo-500 rounded-full blur-2xl opacity-20" />
                                <div className="relative h-16 w-16 rounded-full bg-gradient-to-br from-violet-100 to-indigo-100 dark:from-violet-900/50 dark:to-indigo-900/50 flex items-center justify-center mb-4">
                                    <Sparkles className="h-8 w-8 text-violet-500" />
                                </div>
                            </motion.div>

                            <h3 className="text-lg font-semibold text-slate-700 dark:text-slate-300 mb-2">
                                Ask me anything
                            </h3>
                            <p className="text-sm text-slate-500 dark:text-slate-400 max-w-sm">
                                {hasDocuments
                                    ? "I'll search through your documents and provide answers with source citations."
                                    : "Upload some documents first, then ask questions about them."
                                }
                            </p>

                            {hasDocuments && (
                                <div className="mt-6 flex flex-wrap justify-center gap-2">
                                    {["What is this document about?", "Summarize the key points", "What are the main findings?"].map((suggestion) => (
                                        <button
                                            key={suggestion}
                                            onClick={() => setInput(suggestion)}
                                            className="text-xs px-3 py-1.5 rounded-full bg-violet-50 dark:bg-violet-900/30 text-violet-600 dark:text-violet-400 hover:bg-violet-100 dark:hover:bg-violet-900/50 transition-colors"
                                        >
                                            {suggestion}
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    ) : (
                        <div className="space-y-4">
                            <AnimatePresence>
                                {messages.map((message) => (
                                    <ChatMessage key={message.id} message={message} />
                                ))}
                            </AnimatePresence>
                        </div>
                    )}
                </div>

                {/* Input Area */}
                <div className="p-4 border-t border-slate-200 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-800/50">
                    <form onSubmit={handleSubmit} className="flex gap-2">
                        <Input
                            ref={inputRef}
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            placeholder={hasDocuments ? "Ask a question about your documents..." : "Upload documents to start asking questions"}
                            disabled={!hasDocuments || isSending}
                            className="flex-1"
                        />
                        <Button
                            type="submit"
                            disabled={!input.trim() || isSending || !hasDocuments}
                            className="px-4"
                        >
                            {isSending ? (
                                <Loader2 className="h-4 w-4 animate-spin" />
                            ) : (
                                <Send className="h-4 w-4" />
                            )}
                        </Button>
                    </form>

                    {isSending && (
                        <motion.p
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="text-xs text-slate-500 mt-2 flex items-center gap-1"
                        >
                            <Loader2 className="h-3 w-3 animate-spin" />
                            Searching documents and generating response...
                        </motion.p>
                    )}
                </div>
            </CardContent>
        </Card>
    )
}
