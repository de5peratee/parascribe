import { useEffect, useMemo, useRef, useState } from "react"

import type { ExportFormat, Transcript } from "@/lib/api"
import { exportUrl } from "@/lib/api"
import { formatDuration, formatTime, languageLabel } from "@/lib/format"
import { Input } from "@/components/ui/input"

const formats: ExportFormat[] = ["srt", "vtt", "txt", "json"]

function Highlight({ text, query }: { text: string; query: string }) {
  if (!query) return <>{text}</>

  const haystack = text.toLowerCase()
  const needle = query.toLowerCase()
  const parts: Array<{ value: string; match: boolean }> = []
  let cursor = 0

  while (cursor < text.length) {
    const index = haystack.indexOf(needle, cursor)
    if (index === -1) {
      parts.push({ value: text.slice(cursor), match: false })
      break
    }
    if (index > cursor) {
      parts.push({ value: text.slice(cursor, index), match: false })
    }
    parts.push({ value: text.slice(index, index + needle.length), match: true })
    cursor = index + needle.length
  }

  return (
    <>
      {parts.map((part, index) =>
        part.match ? (
          <mark key={index} className="bg-accent text-foreground">
            {part.value}
          </mark>
        ) : (
          <span key={index}>{part.value}</span>
        )
      )}
    </>
  )
}

async function copyText(text: string) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text)
    return
  }

  const field = document.createElement("textarea")
  field.value = text
  field.style.position = "fixed"
  field.style.opacity = "0"
  document.body.appendChild(field)
  field.select()
  document.execCommand("copy")
  field.remove()
}

export function TranscriptView({ transcript }: { transcript: Transcript }) {
  const [search, setSearch] = useState("")
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">(
    "idle"
  )
  const copyTimer = useRef<number | null>(null)
  const { job, segments } = transcript

  useEffect(() => {
    return () => {
      if (copyTimer.current) window.clearTimeout(copyTimer.current)
    }
  }, [])

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return segments
    return segments.filter((segment) =>
      segment.text.toLowerCase().includes(query)
    )
  }, [search, segments])

  const meta = [
    formatDuration(job.duration_sec),
    languageLabel(job.language),
    `${segments.length} ${segments.length === 1 ? "segment" : "segments"}`,
  ]
    .filter(Boolean)
    .join(", ")

  async function handleCopy() {
    try {
      await copyText(segments.map((segment) => segment.text).join(" "))
      setCopyState("copied")
    } catch {
      setCopyState("failed")
    }

    if (copyTimer.current) window.clearTimeout(copyTimer.current)
    copyTimer.current = window.setTimeout(() => setCopyState("idle"), 1800)
  }

  const copyLabel =
    copyState === "copied"
      ? "Copied"
      : copyState === "failed"
        ? "Copy failed"
        : "Copy transcript"

  return (
    <section
      id="transcript"
      aria-labelledby="transcript-title"
      className="mt-16 border-t border-border pt-8"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <h2
            id="transcript-title"
            className="truncate text-[24px] leading-tight tracking-[-0.01em]"
            title={job.filename}
          >
            {job.filename}
          </h2>
          <p className="mt-1.5 text-[13px] text-muted-foreground">{meta}</p>
        </div>
        <div className="self-start">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex min-h-11 items-center text-[13px] text-foreground underline-offset-4 transition-colors hover:text-primary hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          >
            {copyLabel}
          </button>
          <span className="sr-only" aria-live="polite">
            {copyState === "copied"
              ? "Transcript copied to clipboard."
              : copyState === "failed"
                ? "Could not copy the transcript."
                : ""}
          </span>
        </div>
      </div>

      <div className="mt-7 flex flex-col gap-3 border-b border-border pb-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <label htmlFor="transcript-search" className="sr-only">
            Search transcript
          </label>
          <Input
            id="transcript-search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search transcript"
            className="h-8 w-full rounded-none border-0 border-b border-transparent bg-transparent px-0 text-[14px] shadow-none focus-visible:border-primary focus-visible:ring-0 sm:w-64"
          />
          {search && (
            <span
              className="shrink-0 text-[12px] text-muted-foreground"
              aria-live="polite"
            >
              {filtered.length} {filtered.length === 1 ? "match" : "matches"}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-x-3 text-[12px]">
          <span className="text-muted-foreground">Download</span>
          {formats.map((format) => (
            <a
              key={format}
              href={exportUrl(job.id, format)}
              download={`parascribe-${job.id}.${format}`}
              aria-label={`Download ${format.toUpperCase()}`}
              className="inline-flex min-h-11 items-center text-foreground underline decoration-border underline-offset-4 transition-colors hover:text-primary hover:decoration-primary"
            >
              {format.toUpperCase()}
            </a>
          ))}
        </div>
      </div>

      {segments.length === 0 ? (
        <p className="py-10 text-[14px] text-muted-foreground">
          No speech was detected in this recording.
        </p>
      ) : filtered.length === 0 ? (
        <div className="py-10">
          <p className="text-[14px] text-muted-foreground">
            No matches for “{search.trim()}”.
          </p>
          <button
            type="button"
            onClick={() => setSearch("")}
            className="mt-2 text-[13px] text-foreground underline underline-offset-4 hover:text-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
          >
            Clear search
          </button>
        </div>
      ) : (
        <div className="mt-2">
          {filtered.map((segment) => (
            <div
              key={segment.id}
              className="grid grid-cols-[44px_minmax(0,1fr)] gap-4 py-3 sm:grid-cols-[56px_minmax(0,1fr)] sm:gap-5"
            >
              <time
                dateTime={`PT${Math.round(segment.start)}S`}
                className="pt-0.5 text-[11px] tabular-nums text-muted-foreground sm:text-[12px]"
              >
                {formatTime(segment.start)}
              </time>
              <p className="text-[15px] leading-6 text-foreground sm:text-[16px] sm:leading-7">
                <Highlight text={segment.text} query={search.trim()} />
              </p>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
