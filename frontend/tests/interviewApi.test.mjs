import test from 'node:test'
import assert from 'node:assert/strict'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import * as esbuild from 'esbuild'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const entryPoint = path.resolve(__dirname, '../src/services/interviewApi.ts')

const bundle = await esbuild.build({
  entryPoints: [entryPoint],
  bundle: true,
  write: false,
  format: 'esm',
  platform: 'browser',
})

const moduleUrl =
  'data:text/javascript;base64,' +
  Buffer.from(bundle.outputFiles[0].text, 'utf8').toString('base64')

const { handleResponse, runCode, submitCode } = await import(moduleUrl)

function makeJsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

test('handleResponse extracts error.message on HTTP 503', async () => {
  const detailMsg = 'Code execution is temporarily unavailable in this deployment.'
  const response = makeJsonResponse(
    {
      success: false,
      error: {
        code: 'HTTP_ERROR',
        message: detailMsg,
      },
    },
    503
  )

  await assert.rejects(() => handleResponse(response), (err) => {
    assert.equal(err instanceof Error, true)
    assert.equal(err.message, detailMsg)
    return true
  })
})

test('handleResponse extracts FastAPI HTTPException detail string on HTTP 503', async () => {
  const detailMsg = 'Code execution is temporarily unavailable in this deployment.'
  const response = makeJsonResponse({ detail: detailMsg }, 503)

  await assert.rejects(() => handleResponse(response), (err) => {
    assert.equal(err instanceof Error, true)
    assert.equal(err.message, detailMsg)
    assert.doesNotMatch(err.message, /Request failed with HTTP status/)
    return true
  })
})

test('handleResponse extracts FastAPI validation detail arrays and object messages', async () => {
  const arrayResp = makeJsonResponse(
    { detail: [{ msg: 'Field required' }, { msg: 'Invalid language' }] },
    422
  )
  await assert.rejects(() => handleResponse(arrayResp), {
    message: 'Field required; Invalid language',
  })

  const objResp = makeJsonResponse(
    { detail: { message: 'Sandbox service offline' } },
    503
  )
  await assert.rejects(() => handleResponse(objResp), {
    message: 'Sandbox service offline',
  })
})

test('handleResponse preserves fallback for empty or non-JSON 503 responses', async () => {
  const emptyJsonResp = makeJsonResponse({}, 503)
  await assert.rejects(() => handleResponse(emptyJsonResp), {
    message: 'Request failed with HTTP status 503',
  })

  const textResp = new Response('Service Unavailable', { status: 503 })
  await assert.rejects(() => handleResponse(textResp), {
    message: 'Request failed with HTTP status 503',
  })
})

test('handleResponse preserves success parsing and success=false rejection', async () => {
  const okResp = makeJsonResponse({ success: true, data: { ok: true }, message: 'OK' }, 200)
  const parsed = await handleResponse(okResp)
  assert.deepEqual(parsed, { success: true, data: { ok: true }, message: 'OK' })

  const softErrorResp = makeJsonResponse(
    { success: false, error: { code: 'BAD_STATE', message: 'Cannot continue' } },
    200
  )
  await assert.rejects(() => handleResponse(softErrorResp), {
    message: 'Cannot continue',
  })
})

test('runCode and submitCode surface FastAPI 503 detail messages', async () => {
  const originalFetch = globalThis.fetch
  const expectedMsg = 'Code execution is temporarily unavailable in this deployment.'

  try {
    globalThis.fetch = async () => makeJsonResponse({ detail: expectedMsg }, 503)

    await assert.rejects(
      () =>
        runCode({
          problem_id: 'two-sum',
          language: 'python',
          source_code: 'def two_sum(nums, target): return [0, 1]',
        }),
      { message: expectedMsg }
    )

    await assert.rejects(
      () =>
        submitCode({
          problem_id: 'two-sum',
          language: 'python',
          source_code: 'def two_sum(nums, target): return [0, 1]',
        }),
      { message: expectedMsg }
    )
  } finally {
    globalThis.fetch = originalFetch
  }
})
