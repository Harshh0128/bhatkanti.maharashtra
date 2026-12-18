import { parseArgs } from 'node:util'
import { build, createServer, preview } from 'vite'
import { startVitest } from 'vitest/node'
import config from '../vite.config.js'

const [mode, ...args] = process.argv.slice(2)
const { values } = parseArgs({ args, options: { host: { type: 'string' }, port: { type: 'string' } } })
const serverOptions = { ...config.server }
if (values.host) serverOptions.host = values.host
if (values.port) serverOptions.port = Number(values.port)

// Import the JavaScript config directly so esbuild does not bundle it from parent directories.
const options = { ...config, configFile: false, server: serverOptions }
if (mode === 'build') await build(options)
else if (mode === 'dev') {
  const server = await createServer(options)
  await server.listen()
  server.printUrls()
} else if (mode === 'preview') {
  const server = await preview({ ...options, preview: { ...serverOptions, port: values.port ? Number(values.port) : 4173 } })
  server.printUrls()
} else if (mode === 'test') await startVitest('test', [], { ...config.test, watch: false }, options)
else throw new Error(`Unknown frontend command: ${mode}`)
