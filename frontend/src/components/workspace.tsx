import {
  useEffect,
  useRef,
  useState,
  type DragEvent,
  type FormEvent,
} from "react"

import type { JobStatus, Transcript } from "@/lib/api"
import { createJob, getJob, getTranscript } from "@/lib/api"
import { formatBytes } from "@/lib/format"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { TranscriptView } from "@/components/transcript-view"
import { cn } from "@/lib/utils"

type Phase = "idle" | "uploading" | JobStatus

const ACCEPTED = new Set(["mp3", "wav", "m4a", "mp4", "mov", "webm", "ogg", "flac"])
const ACCEPTED_LABEL = "MP3, WAV, M4A, MP4, MOV, WEBM, OGG, FLAC"
const MAX_UPLOAD_BYTES = 200 * 1024 * 1024

function validateFile(file: File) {
  const extension = file.name.split(".").pop()?.toLowerCase() ?? ""
  if (!ACCEPTED.has(extension)) {
    return `Unsupported file type. Use ${ACCEPTED_LABEL}.`
  }
  if (file.size === 0) return "The selected file is empty."
  if (file.size > MAX_UPLOAD_BYTES) {
    return `The file is ${formatBytes(file.size)}. The limit is 200 MB.`
  }
  return null
}

function isAbort(cause: unknown) {
  return cause instanceof DOMException && cause.name === "AbortError"
}

export function Workspace() {
  const [initialJob] = useState(() =>
    new URLSearchParams(window.location.search).get("job")
  )
  const [file, setFile] = useState<File | null>(null)
  const [language, setLanguage] = useState("auto")
  const [phase, setPhase] = useState<Phase>(initialJob ? "pending" : "idle")
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState(
    initialJob ? "Loading transcript." : ""
  )
  const [error, setError] = useState<string | null>(null)
  const [transcript, setTranscript] = useState<Transcript | null>(null)
  const [dragging, setDragging] = useState(false)

  const inputRef = useRef<HTMLInputElement>(null)
  const pollTimer = useRef<number | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  const busy =
    phase === "uploading" || phase === "pending" || phase === "processing"
  const showProgress = phase === "pending" || phase === "processing"

  useEffect(() => {
    if (!initialJob) return

    const controller = new AbortController()
    abortRef.current = controller
    void pollJob(initialJob, controller.signal)

    return () => {
      controller.abort()
      if (pollTimer.current) {
        window.clearTimeout(pollTimer.current)
        pollTimer.current = null
      }
    }
  }, [initialJob])

  function stopPolling() {
    if (pollTimer.current) {
      window.clearTimeout(pollTimer.current)
      pollTimer.current = null
    }
    abortRef.current?.abort()
    abortRef.current = null
  }

  function fail(cause: unknown) {
    setPhase("failed")
    setMessage("")
    setError(cause instanceof Error ? cause.message : "Something went wrong.")
  }

  function selectFile(next: File | null) {
    if (!next || busy) return
    const problem = validateFile(next)
    if (problem) {
      setError(problem)
      return
    }

    setFile(next)
    setTranscript(null)
    setError(null)
    setPhase("idle")
    setProgress(0)
    setMessage("")
  }

  function clearFile() {
    if (busy) return
    setFile(null)
    setTranscript(null)
    setError(null)
    setPhase("idle")
    setProgress(0)
    setMessage("")
    window.history.replaceState(null, "", window.location.pathname)
    if (inputRef.current) inputRef.current.value = ""
  }

  async function pollJob(id: string, signal: AbortSignal) {
    try {
      const job = await getJob(id, signal)
      if (signal.aborted) return

      setProgress(job.progress)

      if (job.status === "completed") {
        setPhase("processing")
        setMessage("Preparing transcript.")
        setProgress(100)
        const data = await getTranscript(id, signal)
        if (signal.aborted) return
        setTranscript(data)
        setPhase("completed")
        setMessage("")
        return
      }

      if (job.status === "failed") {
        setPhase("failed")
        setMessage("")
        setError(job.error || "Transcription failed.")
        return
      }

      setPhase(job.status)
      setMessage(
        job.status === "pending"
          ? "Queued."
          : `Transcribing, ${job.progress}%.`
      )
      pollTimer.current = window.setTimeout(() => {
        void pollJob(id, signal)
      }, 1200)
    } catch (cause) {
      if (!signal.aborted) fail(cause)
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file || busy) return

    stopPolling()
    const controller = new AbortController()
    abortRef.current = controller

    setTranscript(null)
    setError(null)
    setPhase("uploading")
    setProgress(0)
    setMessage("Uploading.")

    try {
      const created = await createJob(file, language, controller.signal)
      if (controller.signal.aborted) return
      window.history.replaceState(null, "", `?job=${created.id}`)
      await pollJob(created.id, controller.signal)
    } catch (cause) {
      if (!isAbort(cause)) fail(cause)
    }
  }

  function handleDrop(event: DragEvent<HTMLButtonElement>) {
    event.preventDefault()
    setDragging(false)
    selectFile(event.dataTransfer.files?.[0] ?? null)
  }

  const submitLabel =
    phase === "uploading"
      ? "Uploading"
      : phase === "pending" || phase === "processing"
        ? "Transcribing"
        : phase === "failed"
          ? "Try again"
          : phase === "completed"
            ? "Transcribe again"
            : "Transcribe"

  return (
    <section aria-label="Transcribe a recording" className="mt-12">
      <form onSubmit={handleSubmit}>
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          accept="audio/*,video/*,.mp3,.wav,.m4a,.mp4,.mov,.webm,.ogg,.flac"
          onChange={(event) => selectFile(event.target.files?.[0] ?? null)}
        />

        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          onDragEnter={(event) => {
            event.preventDefault()
            if (!busy) setDragging(true)
          }}
          onDragOver={(event) => {
            event.preventDefault()
            if (!busy) setDragging(true)
          }}
          onDragLeave={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget as Node)) {
              setDragging(false)
            }
          }}
          onDrop={handleDrop}
          disabled={busy}
          aria-label="Choose an audio or video file"
          className={cn(
            "flex min-h-[168px] w-full flex-col items-center justify-center gap-2 rounded-lg border border-dashed px-6 py-10 text-center outline-none transition-colors",
            "focus-visible:border-primary focus-visible:ring-2 focus-visible:ring-ring/20",
            dragging
              ? "border-primary bg-accent"
              : "border-input hover:border-primary/60",
            busy && "cursor-not-allowed opacity-60"
          )}
        >
          {file ? (
            <>
              <span className="max-w-full truncate text-[15px] font-medium text-foreground">
                {file.name}
              </span>
              <span className="text-[13px] text-muted-foreground">
                {formatBytes(file.size)}. Click to choose another file.
              </span>
            </>
          ) : (
            <>
              <span className="font-display text-[19px] text-foreground">
                Drop a recording here
              </span>
              <span className="text-[13px] text-muted-foreground">
                or choose a file from your computer
              </span>
            </>
          )}
        </button>

        <div className="mt-2 flex items-start justify-between gap-4">
          <p className="text-[12px] leading-5 text-muted-foreground">
            {ACCEPTED_LABEL}. Up to 200 MB.
          </p>
          {file && (
            <button
              type="button"
              onClick={clearFile}
              disabled={busy}
              className="shrink-0 text-[12px] text-muted-foreground underline-offset-4 transition-colors hover:text-foreground hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:opacity-40"
            >
              Remove
            </button>
          )}
        </div>

        <div className="mt-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="w-full sm:w-52">
            <label
              htmlFor="language"
              className="block text-[13px] text-muted-foreground"
            >
              Language
            </label>
            <Select
              value={language}
              onValueChange={setLanguage}
              disabled={busy}
            >
              <SelectTrigger id="language" className="mt-1.5">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="auto">Detect automatically</SelectItem>
                <SelectItem value="ru">Russian</SelectItem>
                <SelectItem value="en">English</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {file ? (
            <Button
              type="submit"
              size="lg"
              className="w-full sm:w-auto sm:min-w-40"
              disabled={busy}
            >
              {submitLabel}
            </Button>
          ) : (
            <Button
              type="button"
              size="lg"
              className="w-full sm:w-auto sm:min-w-44"
              onClick={() => inputRef.current?.click()}
              disabled={busy}
            >
              Choose a recording
            </Button>
          )}
        </div>

        <div className="mt-4 min-h-5" aria-live="polite">
          {error ? (
            <p className="text-[13px] leading-5 text-destructive">{error}</p>
          ) : message ? (
            <p className="text-[13px] leading-5 text-muted-foreground">
              {message}
            </p>
          ) : null}
        </div>

        {showProgress && (
          <Progress
            value={progress}
            aria-label="Transcription progress"
            className="mt-1"
          />
        )}
      </form>

      {transcript && <TranscriptView transcript={transcript} />}
    </section>
  )
}
