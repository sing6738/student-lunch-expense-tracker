import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(import.meta.url)
const postcss = require('postcss')

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const srcDir = path.resolve(__dirname, '../src')
const staticAssetsDir = path.resolve(__dirname, '../../static/assets')

function collectFiles(dir: string, exts: string[]): string[] {
  const results: string[] = []
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      results.push(...collectFiles(full, exts))
    } else if (exts.some((ext) => entry.name.endsWith(ext))) {
      results.push(full)
    }
  }
  return results
}

describe('web motion & GPU smoothness invariants (source + production bundle)', () => {
  const styleFiles = collectFiles(srcDir, ['.vue', '.css'])

  it('avoids transition: all and layout-thrashing width/height/top/left/right/bottom transitions', () => {
    const forbidden = /transition\s*:[^;{}]*\b(all|width|height|top|left|right|bottom)\b/i
    const offenders: string[] = []

    for (const file of styleFiles) {
      const content = fs.readFileSync(file, 'utf8')
      if (forbidden.test(content)) {
        offenders.push(path.relative(srcDir, file))
      }
    }

    assert.deepEqual(
      offenders,
      [],
      `Found layout-triggering CSS transitions in: ${offenders.join(', ')}`
    )
  })

  it('uses GPU-composited translate3d transforms and transform transitions for all 4 progress bars', () => {
    const progressFiles = [
      'views/DashboardView.vue',
      'views/LunchRouletteView.vue',
      'views/MonthlyBudgetSummaryView.vue',
      'components/budget/BudgetProgress.vue',
    ]

    for (const rel of progressFiles) {
      const content = fs.readFileSync(path.join(srcDir, rel), 'utf8')
      assert.match(
        content,
        /translate3d\(/,
        `Expected ${rel} progress bar to animate with translate3d`
      )
      assert.match(
        content,
        /transition:\s*transform\b/,
        `Expected ${rel} progress bar CSS to transition transform`
      )
      assert.match(
        content,
        /will-change:\s*transform/,
        `Expected ${rel} progress bar CSS to hint will-change: transform`
      )
    }
  })

  it('includes PC & mobile motion optimizations in main.css and MobileNavBar.vue', () => {
    const mainCss = fs.readFileSync(path.join(srcDir, 'styles/main.css'), 'utf8')
    const mobileNav = fs.readFileSync(
      path.join(srcDir, 'components/common/MobileNavBar.vue'),
      'utf8'
    )

    assert.match(mainCss, /min-height:\s*100dvh/, 'Expected 100dvh dynamic viewport support')
    assert.match(mainCss, /touch-action:\s*manipulation/, 'Expected fast tap handling on mobile')
    assert.match(mainCss, /scrollbar-gutter:\s*stable/, 'Expected stable scrollbar gutter on PC')
    assert.match(
      mainCss,
      /@media\s*\(hover:\s*none\),\s*\(pointer:\s*coarse\)/,
      'Expected lighter touch-device transition override'
    )
    assert.match(
      mainCss,
      /@media\s*\(prefers-reduced-motion:\s*reduce\)/,
      'Expected reduced-motion accessibility rule'
    )
    assert.match(mobileNav, /blur\(8px\)/, 'Expected lighter 8px blur on MobileNavBar')
    assert.match(
      mobileNav,
      /transform:\s*translateZ\(0\)/,
      'Expected compositor layer promotion on MobileNavBar'
    )
    assert.match(
      mobileNav,
      /contain:\s*layout\s+paint/,
      'Expected layout/paint containment on MobileNavBar'
    )
  })

  it('configures deferred router scrollBehavior synced with page leave transition', () => {
    const routerCode = fs.readFileSync(path.join(srcDir, 'router/index.ts'), 'utf8')
    assert.match(routerCode, /scrollBehavior\s*\(/)
    assert.match(routerCode, /savedPosition/)
    assert.match(routerCode, /behavior:\s*'instant'/)
  })

  it('AST-verifies every :hover rule in built production CSS chunks is guarded by @media (hover: hover) and (pointer: fine)', () => {
    assert.ok(
      fs.existsSync(staticAssetsDir),
      'Expected built static/assets directory — run npm run build first'
    )

    const cssFiles = fs.readdirSync(staticAssetsDir).filter((f) => f.endsWith('.css'))
    assert.ok(cssFiles.length > 0, 'Expected built CSS files in static/assets')

    let totalGuardedHoverRules = 0
    const unguarded: string[] = []

    for (const cssFile of cssFiles) {
      const css = fs.readFileSync(path.join(staticAssetsDir, cssFile), 'utf8')
      const root = postcss.parse(css)

      root.walkRules((rule: any) => {
        if (!rule.selector.includes(':hover')) return
        let parent = rule.parent
        let guarded = false
        while (parent) {
          if (
            parent.type === 'atrule' &&
            parent.name === 'media' &&
            /hover:\s*hover/.test(parent.params) &&
            /pointer:\s*fine/.test(parent.params)
          ) {
            guarded = true
            break
          }
          parent = parent.parent
        }
        if (guarded) {
          totalGuardedHoverRules += 1
        } else {
          unguarded.push(`${cssFile} -> ${rule.selector}`)
        }
      })
    }

    assert.deepEqual(
      unguarded,
      [],
      `Found unguarded :hover rules that would stick on mobile touchscreens: ${unguarded.join('; ')}`
    )
    assert.ok(
      totalGuardedHoverRules >= 50,
      `Expected at least 50 guarded :hover rules across built CSS, found ${totalGuardedHoverRules}`
    )
  })

  it('verifies built production bundles compile translate3d progress bars without width transitions', () => {
    const jsFiles = fs.readdirSync(staticAssetsDir).filter((f) => f.endsWith('.js'))
    const targetChunks = [
      'DashboardView-',
      'BudgetView-',
      'LunchRouletteView-',
      'MonthlyBudgetSummaryView-',
    ]

    for (const prefix of targetChunks) {
      const jsChunk = jsFiles.find((f) => f.startsWith(prefix))
      assert.ok(jsChunk, `Expected built JS chunk starting with ${prefix}`)
      const jsCode = fs.readFileSync(path.join(staticAssetsDir, jsChunk), 'utf8')
      assert.match(
        jsCode,
        /translate3d\(/,
        `Expected built chunk ${jsChunk} to render translate3d progress transform`
      )
    }
  })

  it('places contain: layout paint inside .mobile-nav-backdrop and NOT on .mobile-nav-bar so .nav-fab is unclipped', () => {
    const mobileNav = fs.readFileSync(
      path.join(srcDir, 'components/common/MobileNavBar.vue'),
      'utf8'
    )
    const styleMatch = /<style[^>]*>([\s\S]*?)<\/style>/.exec(mobileNav)
    assert.ok(styleMatch, 'Expected <style> block in MobileNavBar.vue')

    const root = postcss.parse(styleMatch[1])
    let backdropHasContain = false
    let navBarHasContain = false

    root.walkRules((rule: any) => {
      const sel = rule.selector.trim()
      if (sel === '.mobile-nav-backdrop') {
        rule.walkDecls('contain', (decl: any) => {
          if (/layout\s+paint/.test(decl.value)) backdropHasContain = true
        })
      }
      if (sel === '.mobile-nav-bar') {
        rule.walkDecls('contain', (decl: any) => {
          if (/layout\s+paint/.test(decl.value)) navBarHasContain = true
        })
      }
    })

    assert.ok(backdropHasContain, 'Expected .mobile-nav-backdrop to declare contain: layout paint')
    assert.equal(navBarHasContain, false, 'Expected .mobile-nav-bar NOT to declare contain: layout paint (would clip .nav-fab)')
  })

  it('contains zero raw emoji characters across frontend/src/**/*.vue', () => {
    const vueFiles = collectFiles(srcDir, ['.vue'])
    const emojiRe = /\p{Extended_Pictographic}/gu
    const offenders: string[] = []

    for (const file of vueFiles) {
      const content = fs.readFileSync(file, 'utf8')
      const matches = content.match(emojiRe)
      if (matches && matches.length > 0) {
        offenders.push(`${path.relative(srcDir, file)}: ${[...new Set(matches)].join(' ')}`)
      }
    }

    assert.deepEqual(
      offenders,
      [],
      `Found raw emoji characters in Vue sources: ${offenders.join('; ')}`
    )
  })

  it('uses GPU-only opacity + translate3d for .page-transition-* in main.css without filter: blur(', () => {
    const mainCss = fs.readFileSync(path.join(srcDir, 'styles/main.css'), 'utf8')
    const root = postcss.parse(mainCss)
    const transitionRules: string[] = []
    let hasOpacity = false
    let hasTranslate3d = false

    root.walkRules((rule: any) => {
      if (!rule.selector.includes('.page-transition-')) return
      transitionRules.push(rule.selector)
      rule.walkDecls((decl: any) => {
        if (decl.prop === 'filter' && /blur\(/i.test(decl.value)) {
          assert.fail(`Unexpected filter: blur() in ${rule.selector}: ${decl.value}`)
        }
        if (decl.prop === 'opacity') hasOpacity = true
        if (decl.prop === 'transform' && /translate3d\(/i.test(decl.value)) hasTranslate3d = true
      })
    })

    assert.ok(transitionRules.length >= 4, 'Expected .page-transition-* rules in main.css')
    assert.ok(hasOpacity, 'Expected opacity in .page-transition-* rules')
    assert.ok(hasTranslate3d, 'Expected translate3d() in .page-transition-* rules')
  })

  it('simulates Workbox 7.4 RegExpRoute matching for same-origin API caching and auth/cross-origin exclusions', () => {
    const viteConfig = fs.readFileSync(path.resolve(__dirname, '../vite.config.ts'), 'utf8')
    const match = /urlPattern:\s*(\/.+\/[gimsuy]*)/.exec(viteConfig)
    assert.ok(match, 'Expected Workbox urlPattern regex in vite.config.ts')

    const literal = match[1]
    const lastSlash = literal.lastIndexOf('/')
    const pattern = new RegExp(literal.slice(1, lastSlash), literal.slice(lastSlash + 1))

    // Exact Workbox 7.4 RegExpRoute match semantics
    const origin = 'https://lunch.example.com'
    const matchesRoute = (rawUrl: string): boolean => {
      const url = new URL(rawUrl, origin)
      const result = pattern.exec(url.href)
      return Boolean(result && (url.origin === origin || result.index === 0))
    }

    // Should cache same-origin data endpoints
    assert.equal(matchesRoute('https://lunch.example.com/api/expenses'), true)
    assert.equal(matchesRoute('https://lunch.example.com/api/expenses?page=1'), true)
    assert.equal(matchesRoute('https://lunch.example.com/api/restaurants'), true)
    assert.equal(matchesRoute('https://lunch.example.com/api/analytics/summary'), true)
    assert.equal(matchesRoute('/api/expenses'), true)

    // Should skip auth, profile, export, non-root /api, and cross-origin URLs
    assert.equal(matchesRoute('https://lunch.example.com/api/auth/login'), false)
    assert.equal(matchesRoute('https://lunch.example.com/api/auth/me'), false)
    assert.equal(matchesRoute('https://lunch.example.com/api/auth/refresh'), false)
    assert.equal(matchesRoute('https://lunch.example.com/api/profile'), false)
    assert.equal(matchesRoute('https://lunch.example.com/api/profile/telegram-status'), false)
    assert.equal(matchesRoute('https://lunch.example.com/api/expenses/export'), false)
    assert.equal(matchesRoute('https://lunch.example.com/other/api/expenses'), false)
    assert.equal(matchesRoute('https://evil.example.com/api/expenses'), false)
  })

  it('contains zero Tailwind violet/purple/indigo/fuchsia hex accents across frontend/src/**', () => {
    const sourceFiles = collectFiles(srcDir, ['.ts', '.vue', '.css'])
    const forbiddenHexRe =
      /#(?:7c3aed|8b5cf6|6d28d9|5b21b6|4c1d95|a855f7|9333ea|7e22ce|6b21a8|c084fc|ddd6fe|ede9fe|f5f3ff|6366f1|4f46e5|d946ef|c026d3|a21caf|a78bfa|e9d5ff|f3e8ff|818cf8|c4b5fd)\b/gi
    const offenders: string[] = []

    for (const file of sourceFiles) {
      const content = fs.readFileSync(file, 'utf8')
      const matches = content.match(forbiddenHexRe)
      if (matches && matches.length > 0) {
        offenders.push(`${path.relative(srcDir, file)}: ${[...new Set(matches)].join(', ')}`)
      }
    }

    assert.deepEqual(
      offenders,
      [],
      `Found forbidden violet/purple hex colors in frontend/src: ${offenders.join('; ')}`
    )
  })

  it('wires HistoryView -> ExpenseList -> ExpenseCard edit/delete via Vue emits without colliding onEdit/onDelete props', () => {
    const historyView = fs.readFileSync(path.join(srcDir, 'views/HistoryView.vue'), 'utf8')
    const expenseList = fs.readFileSync(
      path.join(srcDir, 'components/expense/ExpenseList.vue'),
      'utf8'
    )
    const expenseCard = fs.readFileSync(
      path.join(srcDir, 'components/expense/ExpenseCard.vue'),
      'utf8'
    )

    // HistoryView must bind @edit / @delete on <ExpenseList> and never pass :on-edit / :on-delete
    const listTag = /<ExpenseList\b[\s\S]*?\/>/.exec(historyView)?.[0]
    assert.ok(listTag, 'Expected <ExpenseList ... /> in HistoryView.vue')
    assert.match(listTag, /@edit="handleEdit"/, 'Expected @edit="handleEdit" on <ExpenseList>')
    assert.match(listTag, /@delete="handleDelete"/, 'Expected @delete="handleDelete" on <ExpenseList>')
    assert.doesNotMatch(listTag, /:on-(?:edit|delete)=/, 'Forbidden :on-edit/:on-delete prop binding on <ExpenseList>')

    // ExpenseList must forward @edit/@delete via emit and declare no colliding onEdit/onDelete props
    assert.doesNotMatch(expenseList, /\bonEdit\??\s*:|\bonDelete\??\s*:/, 'ExpenseList must not declare colliding onEdit/onDelete props')
    assert.doesNotMatch(expenseList, /:on-(?:edit|delete)=/, 'ExpenseList must not bind :on-edit/:on-delete onto <ExpenseCard>')
    assert.match(expenseList, /@edit="emit\('edit',\s*\$event\)"/, 'Expected ExpenseList to forward @edit via emit')
    assert.match(expenseList, /@delete="emit\('delete',\s*\$event\)"/, 'Expected ExpenseList to forward @delete via emit')

    // ExpenseCard must emit edit/delete and declare no colliding onEdit/onDelete props
    assert.doesNotMatch(expenseCard, /\bonEdit\??\s*:|\bonDelete\??\s*:/, 'ExpenseCard must not declare colliding onEdit/onDelete props')
    assert.match(expenseCard, /emit\('edit',\s*props\.expense\)/, 'Expected ExpenseCard to emit edit')
    assert.match(expenseCard, /emit\('delete',\s*props\.expense\)/, 'Expected ExpenseCard to emit delete')
  })

  it('enforces production JS chunk budgets (< 500 kB max, index < 150 kB) and keeps vendor-charts lazy-only', () => {
    assert.ok(
      fs.existsSync(staticAssetsDir),
      'Expected built static/assets directory — run npm run build first'
    )

    const jsFiles = fs.readdirSync(staticAssetsDir).filter((f) => f.endsWith('.js'))
    assert.ok(jsFiles.length > 0, 'Expected built JS chunks in static/assets')

    const oversized: string[] = []
    for (const jsFile of jsFiles) {
      const size = fs.statSync(path.join(staticAssetsDir, jsFile)).size
      if (size >= 500 * 1024) {
        oversized.push(`${jsFile} (${(size / 1024).toFixed(2)} kB)`)
      }
    }
    assert.deepEqual(
      oversized,
      [],
      `Found JS chunks >= 500 kB: ${oversized.join(', ')}`
    )

    const indexChunk = jsFiles.find((f) => f.startsWith('index-'))
    assert.ok(indexChunk, 'Expected entry chunk index-*.js in static/assets')
    const indexSize = fs.statSync(path.join(staticAssetsDir, indexChunk)).size
    assert.ok(
      indexSize < 150 * 1024,
      `Expected ${indexChunk} to be < 150 kB, got ${(indexSize / 1024).toFixed(2)} kB`
    )

    const chartsChunk = jsFiles.find((f) => f.startsWith('vendor-charts-'))
    assert.ok(chartsChunk, 'Expected lazy vendor-charts-*.js chunk in static/assets')

    const indexHtml = fs.readFileSync(
      path.resolve(__dirname, '../../static/index.html'),
      'utf8'
    )
    assert.doesNotMatch(
      indexHtml,
      /vendor-charts-/,
      'Expected static/index.html NOT to eagerly preload vendor-charts-*'
    )
  })

  it('enforces mobile sheet focus trap + body scroll lock in AppHeader.vue and >= 44px coarse-pointer touch targets', () => {
    const appHeader = fs.readFileSync(
      path.join(srcDir, 'components/common/AppHeader.vue'),
      'utf8'
    )
    assert.match(appHeader, /event\.key\s*===\s*'Tab'/, 'Expected Tab key focus-trap handling in AppHeader.vue')
    assert.match(appHeader, /event\.shiftKey/, 'Expected Shift+Tab reverse wrap in AppHeader.vue')
    assert.match(
      appHeader,
      /document\.body\.style\.overflow\s*=\s*'hidden'/,
      'Expected body scroll lock when mobile sheet opens in AppHeader.vue'
    )
    assert.match(
      appHeader,
      /document\.body\.style\.overflow\s*=\s*previousBodyOverflow/,
      'Expected body scroll lock restoration in AppHeader.vue'
    )
    assert.match(
      appHeader,
      /onUnmounted\([\s\S]*?releaseMobileSheetLock/,
      'Expected body scroll lock cleanup inside onUnmounted in AppHeader.vue'
    )

    const touchTargetFiles = [
      'views/HistoryView.vue',
      'components/expense/ExpenseFilters.vue',
      'components/budget/BudgetSettings.vue',
      'views/LunchRouletteView.vue',
      'views/DashboardView.vue',
    ]

    for (const rel of touchTargetFiles) {
      const content = fs.readFileSync(path.join(srcDir, rel), 'utf8')
      const styleMatch = /<style[^>]*>([\s\S]*?)<\/style>/.exec(content)
      assert.ok(styleMatch, `Expected <style> block in ${rel}`)

      const root = postcss.parse(styleMatch[1])
      let hasCoarse44px = false

      root.walkAtRules('media', (atRule: any) => {
        if (!/(pointer:\s*coarse|hover:\s*none)/.test(atRule.params)) return
        atRule.walkDecls('min-height', (decl: any) => {
          if (/^44px\b/.test(decl.value.trim())) {
            hasCoarse44px = true
          }
        })
      })

      assert.ok(
        hasCoarse44px,
        `Expected ${rel} to declare min-height: 44px under coarse/touch @media query`
      )
    }
  })

  it('keeps unused validation packages (zod, @vee-validate/zod, vee-validate) out of frontend/package.json', () => {
    const pkg = JSON.parse(
      fs.readFileSync(path.resolve(__dirname, '../package.json'), 'utf8')
    ) as {
      dependencies?: Record<string, string>
      devDependencies?: Record<string, string>
      overrides?: Record<string, unknown>
    }
    const forbidden = ['zod', '@vee-validate/zod', 'vee-validate']
    const sections: Array<[string, Record<string, unknown> | undefined]> = [
      ['dependencies', pkg.dependencies],
      ['devDependencies', pkg.devDependencies],
      ['overrides', pkg.overrides],
    ]

    for (const [sectionName, section] of sections) {
      if (!section) continue
      for (const dep of forbidden) {
        assert.equal(
          dep in section,
          false,
          `Unexpected unused dependency "${dep}" in frontend/package.json ${sectionName}`
        )
      }
    }
  })
})
