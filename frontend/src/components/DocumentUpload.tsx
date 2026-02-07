"use client"

import { useCallback, useState } from "react"
import { useDropzone } from "react-dropzone"
import { motion, AnimatePresence } from "framer-motion"
import { Upload, FileText, Image, File, X, CheckCircle, Loader2, AlertCircle } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

interface UploadedFile {
    id: string
    name: string
    size: number
    type: string
    status: "uploading" | "processing" | "completed" | "error"
    progress: number
    error?: string
}

interface DocumentUploadProps {
    onUpload: (file: File) => Promise<string>
    onUploadComplete?: (documentId: string) => void
}

export function DocumentUpload({ onUpload, onUploadComplete }: DocumentUploadProps) {
    const [files, setFiles] = useState<UploadedFile[]>([])

    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        for (const file of acceptedFiles) {
            const fileId = `${Date.now()}-${file.name}`

            setFiles(prev => [...prev, {
                id: fileId,
                name: file.name,
                size: file.size,
                type: file.type,
                status: "uploading",
                progress: 0,
            }])

            try {
                // Simulate upload progress
                const progressInterval = setInterval(() => {
                    setFiles(prev => prev.map(f =>
                        f.id === fileId && f.status === "uploading"
                            ? { ...f, progress: Math.min(f.progress + 10, 90) }
                            : f
                    ))
                }, 200)

                const documentId = await onUpload(file)

                clearInterval(progressInterval)

                setFiles(prev => prev.map(f =>
                    f.id === fileId
                        ? { ...f, status: "processing", progress: 100 }
                        : f
                ))

                // Simulate processing
                setTimeout(() => {
                    setFiles(prev => prev.map(f =>
                        f.id === fileId
                            ? { ...f, status: "completed" }
                            : f
                    ))
                    onUploadComplete?.(documentId)
                }, 2000)

            } catch {
                setFiles(prev => prev.map(f =>
                    f.id === fileId
                        ? { ...f, status: "error", error: "Upload failed" }
                        : f
                ))
            }
        }
    }, [onUpload, onUploadComplete])

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: {
            "application/pdf": [".pdf"],
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
            "image/png": [".png"],
            "image/jpeg": [".jpg", ".jpeg"],
            "image/tiff": [".tiff", ".tif"],
        },
        maxSize: 50 * 1024 * 1024, // 50MB
    })

    const removeFile = (id: string) => {
        setFiles(prev => prev.filter(f => f.id !== id))
    }

    const getFileIcon = (type: string) => {
        if (type.includes("pdf")) return <FileText className="h-5 w-5 text-red-500" />
        if (type.includes("image")) return <Image className="h-5 w-5 text-blue-500" />
        return <File className="h-5 w-5 text-slate-500" />
    }

    const formatSize = (bytes: number) => {
        if (bytes < 1024) return `${bytes} B`
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    }

    return (
        <Card className="h-full">
            <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-2">
                    <Upload className="h-5 w-5 text-violet-500" />
                    Upload Documents
                </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
                {/* Drop Zone */}
                <div
                    {...getRootProps()}
                    className={cn(
                        "relative border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-300 hover:scale-[1.01] active:scale-[0.99]",
                        isDragActive
                            ? "border-violet-500 bg-violet-50 dark:bg-violet-950/30"
                            : "border-slate-300 dark:border-slate-600 hover:border-violet-400 hover:bg-slate-50 dark:hover:bg-slate-800/50"
                    )}
                >
                    <input {...getInputProps()} />

                    <motion.div
                        animate={{ y: isDragActive ? -5 : 0 }}
                        transition={{ duration: 0.2 }}
                    >
                        <div className={cn(
                            "mx-auto h-14 w-14 rounded-full flex items-center justify-center mb-4 transition-colors",
                            isDragActive
                                ? "bg-violet-100 dark:bg-violet-900/50"
                                : "bg-slate-100 dark:bg-slate-800"
                        )}>
                            <Upload className={cn(
                                "h-7 w-7 transition-colors",
                                isDragActive ? "text-violet-500" : "text-slate-400"
                            )} />
                        </div>

                        <p className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                            {isDragActive ? "Drop files here" : "Drag & drop files here"}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400 mb-3">
                            or click to browse
                        </p>
                        <p className="text-xs text-slate-400 dark:text-slate-500">
                            PDF, DOCX, PNG, JPG, TIFF (max 50MB)
                        </p>
                    </motion.div>
                </div>

                {/* File List */}
                <AnimatePresence>
                    {files.length > 0 && (
                        <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: "auto" }}
                            exit={{ opacity: 0, height: 0 }}
                            className="space-y-2"
                        >
                            {files.map((file) => (
                                <motion.div
                                    key={file.id}
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    exit={{ opacity: 0, x: 20 }}
                                    className="flex items-center gap-3 p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700"
                                >
                                    {getFileIcon(file.type)}

                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-medium text-slate-700 dark:text-slate-300 truncate">
                                            {file.name}
                                        </p>
                                        <p className="text-xs text-slate-500">
                                            {formatSize(file.size)}
                                        </p>

                                        {file.status === "uploading" && (
                                            <div className="mt-1 h-1 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                                                <motion.div
                                                    className="h-full bg-gradient-to-r from-violet-500 to-indigo-500"
                                                    initial={{ width: 0 }}
                                                    animate={{ width: `${file.progress}%` }}
                                                />
                                            </div>
                                        )}
                                    </div>

                                    <div className="flex items-center gap-2">
                                        {file.status === "uploading" && (
                                            <Loader2 className="h-4 w-4 text-violet-500 animate-spin" />
                                        )}
                                        {file.status === "processing" && (
                                            <div className="flex items-center gap-1 text-amber-500">
                                                <Loader2 className="h-4 w-4 animate-spin" />
                                                <span className="text-xs">Processing</span>
                                            </div>
                                        )}
                                        {file.status === "completed" && (
                                            <CheckCircle className="h-5 w-5 text-emerald-500" />
                                        )}
                                        {file.status === "error" && (
                                            <AlertCircle className="h-5 w-5 text-red-500" />
                                        )}

                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            className="h-7 w-7"
                                            onClick={() => removeFile(file.id)}
                                        >
                                            <X className="h-4 w-4" />
                                        </Button>
                                    </div>
                                </motion.div>
                            ))}
                        </motion.div>
                    )}
                </AnimatePresence>
            </CardContent>
        </Card>
    )
}
