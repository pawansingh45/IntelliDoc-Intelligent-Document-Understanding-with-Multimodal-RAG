"use client"

import { useEffect, useState } from "react"
import { Moon, Sun } from "lucide-react"
import { useTheme } from "next-themes"

export function ThemeToggle() {
    const { setTheme, resolvedTheme } = useTheme()
    const [mounted, setMounted] = useState(false)

    useEffect(() => {
        setMounted(true)
    }, [])

    const toggleTheme = () => {
        setTheme(resolvedTheme === "dark" ? "light" : "dark")
    }

    // Render a consistent placeholder during SSR to prevent hydration mismatch
    // This must be exactly the same on server and initial client render
    if (!mounted) {
        return (
            <div
                className="w-10 h-10 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center"
                aria-hidden="true"
            >
                <Sun className="h-5 w-5 text-slate-400" />
            </div>
        )
    }

    const isDark = resolvedTheme === "dark"

    return (
        <div
            onClick={toggleTheme}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === "Enter" && toggleTheme()}
            className="w-10 h-10 rounded-full bg-slate-100 dark:bg-slate-800 flex items-center justify-center cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
            aria-label={`Switch to ${isDark ? "light" : "dark"} mode`}
        >
            {isDark ? (
                <Moon className="h-5 w-5 text-violet-400" />
            ) : (
                <Sun className="h-5 w-5 text-amber-500" />
            )}
        </div>
    )
}
