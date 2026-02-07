"use client"

import { motion } from "framer-motion"
import { FileText, ExternalLink, ChevronDown, ChevronUp } from "lucide-react"
import { useState } from "react"
import { cn } from "@/lib/utils"

interface Citation {
    document_id: string
    document_name: string
    page_number: number
    chunk_text: string
    relevance_score: number
}

interface SourceCitationProps {
    citations: Citation[]
}

export function SourceCitation({ citations }: SourceCitationProps) {
    const [expanded, setExpanded] = useState(false)

    if (citations.length === 0) return null

    const displayedCitations = expanded ? citations : citations.slice(0, 2)

    return (
        <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-3 space-y-2"
        >
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400 flex items-center gap-1">
                <FileText className="h-3 w-3" />
                Sources ({citations.length})
            </p>

            <div className="space-y-2">
                {displayedCitations.map((citation, index) => (
                    <motion.div
                        key={`${citation.document_id}-${citation.page_number}-${index}`}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: index * 0.05 }}
                        className="group relative rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-800/50 p-3 hover:border-violet-300 dark:hover:border-violet-700 transition-colors"
                    >
                        {/* Relevance indicator */}
                        <div className="absolute top-3 right-3">
                            <div className={cn(
                                "h-2 w-2 rounded-full",
                                citation.relevance_score > 0.7
                                    ? "bg-emerald-500"
                                    : citation.relevance_score > 0.5
                                        ? "bg-amber-500"
                                        : "bg-slate-400"
                            )} />
                        </div>

                        <div className="flex items-start gap-2">
                            <div className="p-1.5 rounded bg-violet-100 dark:bg-violet-900/30">
                                <FileText className="h-3 w-3 text-violet-600 dark:text-violet-400" />
                            </div>

                            <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-2 mb-1">
                                    <p className="text-xs font-medium text-slate-700 dark:text-slate-300 truncate">
                                        {citation.document_name}
                                    </p>
                                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-400 flex-shrink-0">
                                        Page {citation.page_number}
                                    </span>
                                </div>

                                <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">
                                    {citation.chunk_text}
                                </p>
                            </div>
                        </div>
                    </motion.div>
                ))}
            </div>

            {citations.length > 2 && (
                <button
                    onClick={() => setExpanded(!expanded)}
                    className="flex items-center gap-1 text-xs text-violet-600 dark:text-violet-400 hover:text-violet-700 dark:hover:text-violet-300 transition-colors"
                >
                    {expanded ? (
                        <>
                            <ChevronUp className="h-3 w-3" />
                            Show less
                        </>
                    ) : (
                        <>
                            <ChevronDown className="h-3 w-3" />
                            Show {citations.length - 2} more sources
                        </>
                    )}
                </button>
            )}
        </motion.div>
    )
}
