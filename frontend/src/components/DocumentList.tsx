"use client"

import { motion } from "framer-motion"
import { FileText, Image, File, Trash2, ChevronRight, Calendar, Layers } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { cn } from "@/lib/utils"

interface Document {
    id: string
    filename: string
    file_type: string
    file_size: number
    page_count: number
    chunk_count: number
    uploaded_at: string
    processed: boolean
}

interface DocumentListProps {
    documents: Document[]
    selectedId?: string
    onSelect: (id: string) => void
    onDelete: (id: string) => void
}

export function DocumentList({ documents, selectedId, onSelect, onDelete }: DocumentListProps) {
    const getFileIcon = (type: string) => {
        if (type === "pdf") return <FileText className="h-5 w-5 text-red-500" />
        if (type === "image") return <Image className="h-5 w-5 text-blue-500" />
        if (type === "docx") return <FileText className="h-5 w-5 text-blue-600" />
        return <File className="h-5 w-5 text-slate-500" />
    }

    const formatSize = (bytes: number) => {
        if (bytes < 1024) return `${bytes} B`
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    }

    const formatDate = (dateStr: string) => {
        const date = new Date(dateStr)
        return date.toLocaleDateString("en-US", { month: "short", day: "numeric" })
    }

    return (

        <Card className="h-full flex flex-col border-violet-100 dark:border-violet-900/20 shadow-sm">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800/50">
                <CardTitle className="flex items-center justify-between">
                    <span className="flex items-center gap-2">
                        <Layers className="h-5 w-5 text-violet-500" />
                        Your Documents
                    </span>
                    <span className="text-sm font-normal text-slate-500">
                        {documents.length} files
                    </span>
                </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 min-h-0 p-0">
                <ScrollArea className="h-full px-4 pb-4">
                    {documents.length === 0 ? (
                        <div className="flex flex-col items-center justify-center h-full text-center py-8">
                            <div className="h-12 w-12 rounded-full bg-slate-100 dark:bg-slate-800 flex items-center justify-center mb-3">
                                <FileText className="h-6 w-6 text-slate-400" />
                            </div>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                No documents yet
                            </p>
                            <p className="text-xs text-slate-400 dark:text-slate-500">
                                Upload your first document to get started
                            </p>
                        </div>
                    ) : (
                        <div className="space-y-2 py-4">
                            {documents.map((doc, index) => (
                                <motion.div
                                    key={doc.id}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: index * 0.05 }}
                                    onClick={() => onSelect(doc.id)}
                                    className={cn(
                                        "group flex items-center gap-3 p-3 rounded-xl cursor-pointer transition-all duration-200",
                                        selectedId === doc.id
                                            ? "bg-gradient-to-r from-violet-50 to-indigo-50 dark:from-violet-950/50 dark:to-indigo-950/50 border border-violet-200 dark:border-violet-800"
                                            : "hover:bg-slate-50 dark:hover:bg-slate-800/50 border border-transparent"
                                    )}
                                >
                                    <div className={cn(
                                        "p-2 rounded-lg transition-colors",
                                        selectedId === doc.id
                                            ? "bg-white dark:bg-slate-800 shadow-sm"
                                            : "bg-slate-100 dark:bg-slate-800"
                                    )}>
                                        {getFileIcon(doc.file_type)}
                                    </div>

                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-medium text-slate-700 dark:text-slate-300 truncate">
                                            {doc.filename}
                                        </p>
                                        <div className="flex items-center gap-3 mt-0.5">
                                            <span className="text-xs text-slate-500 flex items-center gap-1">
                                                <Calendar className="h-3 w-3" />
                                                {formatDate(doc.uploaded_at)}
                                            </span>
                                            <span className="text-xs text-slate-500">
                                                {formatSize(doc.file_size)}
                                            </span>
                                            {doc.processed && (
                                                <span className="text-xs text-emerald-500">
                                                    {doc.chunk_count} chunks
                                                </span>
                                            )}
                                        </div>
                                    </div>

                                    <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            className="h-7 w-7 text-red-500 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950"
                                            onClick={(e) => {
                                                e.stopPropagation()
                                                onDelete(doc.id)
                                            }}
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </Button>
                                        <ChevronRight className={cn(
                                            "h-4 w-4 text-slate-400 transition-transform",
                                            selectedId === doc.id && "rotate-90"
                                        )} />
                                    </div>
                                </motion.div>
                            ))}
                        </div>
                    )}
                </ScrollArea>
            </CardContent>
        </Card>
    )
}
