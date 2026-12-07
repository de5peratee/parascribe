export function Hero() {
  return (
    <section className="pt-14 sm:pt-20">
      <h1 className="max-w-[680px] text-[clamp(2rem,4.5vw,2.75rem)] leading-[1.12] font-medium tracking-[-0.015em] text-balance">
        Long recordings, transcribed locally.
      </h1>
      <p className="mt-5 max-w-[620px] text-[16px] leading-7 text-muted-foreground">
        Upload audio or video. Parascribe splits it at silence, transcribes the
        chunks in parallel, and merges them into one timestamped transcript.
        Runs locally with faster-whisper on CPU or GPU.
      </p>
    </section>
  )
}
