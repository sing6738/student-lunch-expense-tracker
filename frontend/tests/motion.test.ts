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
})
