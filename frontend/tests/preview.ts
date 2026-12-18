import { once } from 'node:events'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { build, preview } from 'vite'

const outDir = await mkdtemp(join(tmpdir(), 'syap-f5-preview-'))

try {
  await build({ build: { outDir, emptyOutDir: false } })
  const { httpServer } = await preview({
    build: { outDir },
    preview: { host: '127.0.0.1', port: 0, strictPort: true },
  })
  const address = httpServer.address()
  if (!address || typeof address === 'string') {
    throw new Error('Vite preview запустился без TCP-адреса.')
  }

  process.once('SIGTERM', () => {
    httpServer.close()
  })
  process.stdout.write(`SYAP_E2E_URL=http://127.0.0.1:${address.port}\n`)
  await once(httpServer, 'close')
} finally {
  await rm(outDir, { recursive: true, force: true })
}
