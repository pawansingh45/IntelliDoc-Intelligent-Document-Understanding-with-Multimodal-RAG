"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Header } from "@/components/Header"
import { DocumentUpload } from "@/components/DocumentUpload"
import { DocumentList } from "@/components/DocumentList"
import { ChatInterface } from "@/components/ChatInterface"
import * as api from "@/services/api"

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

export default function Home() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | undefined>()
  const [isLoading, setIsLoading] = useState(true)

  // Load documents on mount
  useEffect(() => {
    loadDocuments()
  }, [])

  const loadDocuments = async () => {
    try {
      const docs = await api.listDocuments()
      setDocuments(docs)
    } catch (error) {
      console.error("Failed to load documents:", error)
    } finally {
      setIsLoading(false)
    }
  }

  const handleUpload = async (file: File): Promise<string> => {
    const documentId = await api.uploadDocument(file)
    return documentId
  }

  const handleUploadComplete = (documentId: string) => {
    // Poll for status until complete
    const pollStatus = async () => {
      try {
        const status = await api.getProcessingStatus(documentId)
        if (status.status === "completed") {
          loadDocuments()
        } else if (status.status === "processing" || status.status === "pending") {
          setTimeout(pollStatus, 2000)
        }
      } catch (error) {
        console.error("Failed to get status:", error)
      }
    }
    pollStatus()
  }

  const handleDeleteDocument = async (documentId: string) => {
    try {
      await api.deleteDocument(documentId)
      setDocuments(prev => prev.filter(d => d.id !== documentId))
      if (selectedDocumentId === documentId) {
        setSelectedDocumentId(undefined)
      }
    } catch (error) {
      console.error("Failed to delete document:", error)
    }
  }

  const handleSendMessage = async (message: string) => {
    const response = await api.queryDocuments(
      message,
      selectedDocumentId ? [selectedDocumentId] : undefined,
      5
    )
    return response
  }

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-slate-50 dark:bg-slate-950">
      <Header />

      <main className="flex-1 container mx-auto max-w-7xl px-4 py-4 min-h-0">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-full"
        >
          {/* Left Column - Documents */}
          <div className="lg:col-span-1 flex flex-col gap-6 min-h-0">
            <DocumentUpload
              onUpload={handleUpload}
              onUploadComplete={handleUploadComplete}
            />

            <div className="flex-1 min-h-0">
              <DocumentList
                documents={documents}
                selectedId={selectedDocumentId}
                onSelect={setSelectedDocumentId}
                onDelete={handleDeleteDocument}
              />
            </div>
          </div>

          {/* Right Column - Chat */}
          <div className="lg:col-span-2 min-h-0 h-full">
            <ChatInterface
              onSendMessage={handleSendMessage}
              hasDocuments={documents.length > 0}
            />
          </div>
        </motion.div>
      </main>

      {/* Background decorations */}
      <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-violet-500/10 rounded-full blur-3xl opacity-50" />
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-indigo-500/10 rounded-full blur-3xl opacity-50" />
      </div>
    </div>
  )
}
