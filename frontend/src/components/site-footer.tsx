export function SiteFooter() {
  return (
    <footer className="border-t border-border">
      <div className="mx-auto flex w-full max-w-[920px] items-center justify-between gap-4 px-5 py-6 text-[12px] text-muted-foreground sm:px-8">
        <a
          href="https://github.com/de5peratee/parascribe/blob/main/LICENSE"
          target="_blank"
          rel="noreferrer"
          className="inline-flex min-h-11 items-center underline-offset-4 transition-colors hover:text-foreground hover:underline"
        >
          MIT license
        </a>
        <a
          href="https://github.com/de5peratee/parascribe"
          target="_blank"
          rel="noreferrer"
          className="inline-flex min-h-11 items-center underline-offset-4 transition-colors hover:text-foreground hover:underline"
        >
          GitHub
        </a>
      </div>
    </footer>
  )
}
