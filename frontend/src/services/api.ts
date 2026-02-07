import axios from "axios"

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api"

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        "Content-Type": "application/json",
    },
})

// Types
export interface Document {
    id: string
    filename: string
    file_type: string
    file_size: number
    page_count: number
    chunk_count: number
    uploaded_at: string
    processed: boolean
}

export interface Citation {
    document_id: string
    document_name: string
    page_number: number
    chunk_text: string
    relevance_score: number
}

export interface QueryResponse {
    answer: string
    citations: Citation[]
    confidence: number
}

export interface ChatResponse {
    conversation_id: string
    message: {
        role: string
        content: string
        citations: Citation[]
    }
    citations: Citation[]
}

export interface ProcessingStatus {
    document_id: string
    status: "pending" | "processing" | "completed" | "failed"
    progress: number
    message: string
}

// API Functions

export async function uploadDocument(file: File): Promise<string> {
    const formData = new FormData()
    formData.append("file", file)

    const response = await api.post("/upload", formData, {
        headers: {
            "Content-Type": "multipart/form-data",
        },
    })

    return response.data.document.id
}

export async function getProcessingStatus(documentId: string): Promise<ProcessingStatus> {
    const response = await api.get(`/upload/status/${documentId}`)
    return response.data
}

export async function listDocuments(): Promise<Document[]> {
    const response = await api.get("/documents")
    return response.data.documents
}

export async function getDocument(documentId: string): Promise<Document> {
    const response = await api.get(`/documents/${documentId}`)
    return response.data
}

export async function deleteDocument(documentId: string): Promise<void> {
    await api.delete(`/documents/${documentId}`)
}

export async function queryDocuments(
    question: string,
    documentIds?: string[],
    topK: number = 5
): Promise<QueryResponse> {
    const response = await api.post("/query", {
        question,
        document_ids: documentIds,
        top_k: topK,
    })
    return response.data
}

export async function chat(
    message: string,
    conversationId?: string,
    documentIds?: string[]
): Promise<ChatResponse> {
    const response = await api.post("/chat", {
        message,
        conversation_id: conversationId,
        document_ids: documentIds,
    })
    return response.data
}

export default api
