"use client"

import { FileText, Sparkles } from "lucide-react"
import { ThemeToggle } from "@/components/ThemeToggle"
import { motion } from "framer-motion"

export function Header() {
    return (
        <motion.header
            initial={{ y: -20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.5, ease: "easeOut" }}
            className="sticky top-0 z-50 w-full border-b border-slate-200/50 dark:border-slate-700/50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl"
        >
            <div className="container flex h-16 items-center justify-between px-4 mx-auto max-w-7xl">
                <div className="flex items-center gap-3">
                    <div className="relative">
                        <div className="absolute inset-0 bg-gradient-to-r from-violet-600 to-indigo-600 rounded-xl blur-lg opacity-50" />
                        <div className="relative bg-gradient-to-r from-violet-600 to-indigo-600 p-2 rounded-xl">
                            <FileText className="h-6 w-6 text-white" />
                        </div>
                    </div>
                    <div>
                        <h1 className="text-xl font-bold bg-gradient-to-r from-violet-600 via-indigo-600 to-violet-600 bg-clip-text text-transparent">
                            IntelliDoc
                        </h1>
                        <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1">
                            <Sparkles className="h-3 w-3" />
                            AI-Powered Document Intelligence
                        </p>
                    </div>
                </div>

                <div className="flex items-center gap-4">
                    <ThemeToggle />
                </div>
            </div>
        </motion.header>
    )
}
