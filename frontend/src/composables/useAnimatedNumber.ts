import { ref, watch, onUnmounted, type Ref, type ComputedRef } from 'vue'

export interface AnimatedNumberOptions {
  duration?: number
}

function easeOutQuart(t: number): number {
  return 1 - Math.pow(1 - t, 4)
}

function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || !window.matchMedia) return false
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

export function useAnimatedNumber(
  source: Ref<number> | ComputedRef<number> | (() => number),
  options: AnimatedNumberOptions = {}
): Ref<number> {
  const { duration = 420 } = options
  const readSource = () => (typeof source === 'function' ? source() : source.value)
  const initial = Number(readSource()) || 0
  const displayed = ref<number>(initial)

  let rafId: number | null = null

  function cancel() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId)
      rafId = null
    }
  }

  watch(
    readSource,
    (targetRaw, prevRaw) => {
      const target = Number(targetRaw) || 0
      const start = Number.isFinite(displayed.value) ? displayed.value : Number(prevRaw) || 0

      cancel()

      if (target === start || prefersReducedMotion() || (prevRaw === undefined && target === 0)) {
        displayed.value = target
        return
      }

      const startTime = performance.now()
      const delta = target - start
      const keepDecimals = !Number.isInteger(target) || !Number.isInteger(start)

      const tick = (now: number) => {
        const elapsed = now - startTime
        const progress = Math.min(1, elapsed / duration)
        const eased = easeOutQuart(progress)
        const current = start + delta * eased

        if (progress >= 1) {
          displayed.value = target
          rafId = null
        } else {
          displayed.value = keepDecimals ? Math.round(current * 100) / 100 : Math.round(current)
          rafId = requestAnimationFrame(tick)
        }
      }

      rafId = requestAnimationFrame(tick)
    },
    { immediate: false }
  )

  onUnmounted(cancel)

  return displayed
}
