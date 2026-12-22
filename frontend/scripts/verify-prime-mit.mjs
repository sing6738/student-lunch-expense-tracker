import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const nodeModulesRoot = path.resolve(__dirname, '..', 'node_modules')

const REQUIRED_MIT_PACKAGES = ['primevue', '@primevue/themes', 'primeicons']
const FORBIDDEN_PACKAGES = new Set(['@primeui/license-manager'])

function isPrimePackage(name) {
  return name.startsWith('@prime') || name.startsWith('prime')
}

function readJson(filePath) {
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf8'))
  } catch {
    return null
  }
}

function scanNodeModules(dir, found, violations, visitedRealPaths) {
  if (!fs.existsSync(dir)) return

  let entries
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true })
  } catch {
    return
  }

  for (const entry of entries) {
    if (entry.name.startsWith('.')) continue
    const fullPath = path.join(dir, entry.name)

    if (entry.name.startsWith('@') && (entry.isDirectory() || entry.isSymbolicLink())) {
      let scopedEntries
      try {
        scopedEntries = fs.readdirSync(fullPath, { withFileTypes: true })
      } catch {
        continue
      }
      for (const scoped of scopedEntries) {
        if (!scoped.isDirectory() && !scoped.isSymbolicLink()) continue
        const pkgName = `${entry.name}/${scoped.name}`
        if (isPrimePackage(pkgName)) {
          inspectPackage(path.join(fullPath, scoped.name), pkgName, found, violations, visitedRealPaths)
        }
      }
    } else if ((entry.isDirectory() || entry.isSymbolicLink()) && isPrimePackage(entry.name)) {
      inspectPackage(fullPath, entry.name, found, violations, visitedRealPaths)
    }
  }
}

function inspectPackage(pkgDir, pkgName, found, violations, visitedRealPaths) {
  let realPath
  try {
    realPath = fs.realpathSync(pkgDir)
  } catch {
    return
  }
  if (visitedRealPaths.has(realPath)) return
  visitedRealPaths.add(realPath)

  const pkgJsonPath = path.join(pkgDir, 'package.json')
  const pkgJson = readJson(pkgJsonPath)
  if (!pkgJson) return

  const version = pkgJson.version || 'unknown'
  const license = pkgJson.license
  const relPath = path.relative(path.resolve(__dirname, '..'), pkgDir)

  found.push({ name: pkgName, version, license, relPath })

  if (FORBIDDEN_PACKAGES.has(pkgName)) {
    violations.push(`Forbidden proprietary package installed: ${pkgName}@${version} (${relPath})`)
  } else if (license !== 'MIT') {
    violations.push(`Non-MIT license on ${pkgName}@${version}: "${license ?? 'MISSING'}" (${relPath})`)
  }

  // Recursively check nested node_modules inside this Prime package
  scanNodeModules(path.join(pkgDir, 'node_modules'), found, violations, visitedRealPaths)
}

if (!fs.existsSync(nodeModulesRoot)) {
  console.error('ERROR: frontend/node_modules does not exist. Run npm install first.')
  process.exit(1)
}

const found = []
const violations = []
const visitedRealPaths = new Set()

scanNodeModules(nodeModulesRoot, found, violations, visitedRealPaths)

for (const req of REQUIRED_MIT_PACKAGES) {
  const pkgJsonPath = path.join(nodeModulesRoot, req, 'package.json')
  if (!fs.existsSync(pkgJsonPath)) {
    violations.push(`Required MIT package missing: ${req}`)
  }
}

if (violations.length > 0) {
  console.error('Prime MIT license verification FAILED:')
  for (const v of violations) {
    console.error(`  - ${v}`)
  }
  process.exit(1)
}

const unique = [...new Map(found.map((p) => [`${p.name}@${p.version}`, p])).values()]
  .sort((a, b) => a.name.localeCompare(b.name))
console.log(
  `Prime MIT license check passed (${unique.length} packages verified): ${unique
    .map((p) => `${p.name}@${p.version}`)
    .join(', ')}`
)
