export function SiteHeader() {
  return (
    <header className="border-b border-border">
      <div className="mx-auto flex h-16 w-full max-w-[920px] items-center justify-between px-5 sm:px-8">
        <a
          href="/"
          className="inline-flex min-h-11 items-center font-display text-[21px] font-medium tracking-[-0.01em] text-foreground transition-colors hover:text-primary"
        >
          Parascribe
        </a>
        <a
          href="https://github.com/de5peratee/parascribe"
          target="_blank"
          rel="noreferrer"
          className="inline-flex min-h-11 items-center text-[13px] text-muted-foreground underline-offset-4 transition-colors hover:text-foreground hover:underline"
        >
          GitHub
        </a>
      </div>
    </header>
  )
}
