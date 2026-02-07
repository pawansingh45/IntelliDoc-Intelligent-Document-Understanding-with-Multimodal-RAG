"use client"

import { motion } from "framer-motion"
import { User, Bot } from "lucide-react"
import ReactMarkdown from "react-markdown"
import { SourceCitation } from "@/components/SourceCitation"
import { cn } from "@/lib/utils"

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

interface ChatMessageProps {
    message: Message
}

export function ChatMessage({ message }: ChatMessageProps) {
    const isUser = message.role === "user"

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className={cn(
                "flex gap-3",
                isUser && "flex-row-reverse"
            )}
        >
            {/* Avatar */}
            <div className={cn(
                "flex-shrink-0 h-8 w-8 rounded-full flex items-center justify-center",
                isUser
                    ? "bg-gradient-to-br from-violet-500 to-indigo-500"
                    : "bg-gradient-to-br from-slate-600 to-slate-700 dark:from-slate-500 dark:to-slate-600"
            )}>
                {isUser ? (
                    <User className="h-4 w-4 text-white" />
                ) : (
                    <Bot className="h-4 w-4 text-white" />
                )}
            </div>

            {/* Message Content */}
            <div className={cn(
                "flex-1 max-w-[80%]",
                isUser && "flex flex-col items-end"
            )}>
                <div className={cn(
                    "rounded-2xl px-4 py-3",
                    isUser
                        ? "bg-gradient-to-r from-violet-500 to-indigo-500 text-white rounded-tr-sm"
                        : "bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100 rounded-tl-sm"
                )}>
                    {isUser ? (
                        <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                    ) : (
                        <div className="text-sm prose prose-sm dark:prose-invert max-w-none prose-p:my-1 prose-ul:my-1 prose-li:my-0">
                            <ReactMarkdown>{message.content}</ReactMarkdown>
                            {message.isStreaming && (
                                <motion.span
                                    animate={{ opacity: [1, 0.5, 1] }}
                                    transition={{ repeat: Infinity, duration: 1 }}
                                    className="inline-block ml-1"
                                >
                                    ▊
                                </motion.span>
                            )}
                        </div>
                    )}
                </div>

                {/* Timestamp */}
                <p className="text-[10px] text-slate-400 mt-1 px-1">
                    {message.timestamp.toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit"
                    })}
                </p>

                {/* Citations (only for assistant messages) */}
                {!isUser && message.citations && message.citations.length > 0 && (
                    <div className="w-full mt-2">
                        <SourceCitation citations={message.citations} />
                    </div>
                )}
            </div>
        </motion.div>
    )
}
