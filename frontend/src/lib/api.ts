export type JobStatus = "pending" | "processing" | "completed" | "failed"

export type Job = {
  id: string
  filename: string
  status: JobStatus
  progress: number
  language: string | null
  duration_sec: number | null
  error: string | null
  created_at: string
}

export type JobCreated = {
  id: string
  status: JobStatus
}

export type Segment = {
  id: number
  start: number
  end: number
  text: string
  speaker: string | null
}

export type Transcript = {
  job: Job
  segments: Segment[]
}

export type ExportFormat = "srt" | "vtt" | "txt" | "json"

const API_BASE = "/api"

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

async function errorMessage(response: Response, fallback: string) {
  const payload = await response.json().catch(() => null)
  const detail = payload?.detail

  if (typeof detail === "string") return detail
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => (typeof item?.msg === "string" ? item.msg : null))
      .filter(Boolean)
    if (parts.length > 0) return parts.join(". ")
  }
  return fallback
}

export async function createJob(
  file: File,
  language: string,
  signal?: AbortSignal
): Promise<JobCreated> {
  const body = new FormData()
  body.append("file", file)
  if (language === "ru" || language === "en") {
    body.append("language", language)
  }

  const response = await fetch(`${API_BASE}/jobs`, {
    method: "POST",
    body,
    signal,
  })

  if (!response.ok) {
    throw new ApiError(
      await errorMessage(response, "The upload did not go through."),
      response.status
    )
  }

  return response.json()
}

export async function getJob(id: string, signal?: AbortSignal): Promise<Job> {
  const response = await fetch(`${API_BASE}/jobs/${id}`, { signal })

  if (!response.ok) {
    throw new ApiError(
      await errorMessage(response, "Could not read the job status."),
      response.status
    )
  }

  return response.json()
}

export async function getTranscript(
  id: string,
  signal?: AbortSignal
): Promise<Transcript> {
  const response = await fetch(`${API_BASE}/jobs/${id}/transcript`, { signal })

  if (!response.ok) {
    throw new ApiError(
      await errorMessage(response, "Could not load the transcript."),
      response.status
    )
  }

  return response.json()
}

export function exportUrl(id: string, format: ExportFormat) {
  return `${API_BASE}/jobs/${id}/export?format=${format}`
}
