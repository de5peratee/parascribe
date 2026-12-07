import { Hero } from "@/components/hero"
import { SiteFooter } from "@/components/site-footer"
import { SiteHeader } from "@/components/site-header"
import { Workspace } from "@/components/workspace"

export default function App() {
  return (
    <div className="flex min-h-svh flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:top-3 focus:left-3 focus:z-50 focus:bg-background focus:px-3 focus:py-2 focus:text-sm focus:ring-2 focus:ring-ring"
      >
        Skip to content
      </a>

      <SiteHeader />

      <main
        id="main"
        className="mx-auto w-full max-w-[920px] flex-1 px-5 pb-24 sm:px-8"
      >
        <Hero />
        <Workspace />
      </main>

      <SiteFooter />
    </div>
  )
}
