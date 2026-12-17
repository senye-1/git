const JSON_ACCEPT = { Accept: 'application/json' }

function getCookie(name) {
  const prefix = `${name}=`
  const item = document.cookie.split('; ').find((part) => part.startsWith(prefix))
  return item ? decodeURIComponent(item.slice(prefix.length)) : ''
}

async function request(url, options = {}) {
  const method = (options.method || 'GET').toUpperCase()
  const headers = { ...JSON_ACCEPT, ...(options.headers || {}) }
  let body
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }

  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    let token = getCookie('csrftoken')
    if (!token) {
      await getSession()
      token = getCookie('csrftoken')
    }
    if (token) headers['X-CSRFToken'] = token
  }

  let response
  try {
    response = await fetch(url, {
      method,
      credentials: 'same-origin',
      headers,
      body,
    })
  } catch {
    throw new Error('无法连接服务器，请稍后重试')
  }

  let data = null
  try {
    data = await response.json()
  } catch {
    /* 非 JSON 响应按失败处理 */
  }

  if (!response.ok || !data || data.ok === false) {
    throw new Error((data && data.error) || `请求失败（${response.status}）`)
  }
  return data
}

export function getSession() {
  return request('/api/session/')
}

export function getHomeConfig() {
  return request('/api/home-config/')
}

export function saveHomeConfig(config) {
  return request('/api/home-config/', { method: 'PUT', body: config })
}

export function importLegacyHomeConfig(config) {
  return request('/api/home-config/import-legacy/', { method: 'POST', body: config })
}

export function getSensorMatrix() {
  return request('/api/sensor-matrix/')
}

export function getProducts() {
  return request('/api/products/')
}

export function createProduct(product) {
  return request('/api/products/', { method: 'POST', body: product })
}

export function updateProduct(id, product) {
  return request(`/api/products/${encodeURIComponent(id)}/`, { method: 'PUT', body: product })
}

export function deleteProduct(id) {
  return request(`/api/products/${encodeURIComponent(id)}/`, { method: 'DELETE' })
}

export function importLegacyProducts(items) {
  return request('/api/products/import-legacy/', { method: 'POST', body: { items } })
}

export function getParts() {
  return request('/api/parts/')
}

export function createPart(part) {
  return request('/api/parts/', { method: 'POST', body: part })
}

export function updatePart(id, part) {
  return request(`/api/parts/${encodeURIComponent(id)}/`, { method: 'PUT', body: part })
}

export function deletePart(id) {
  return request(`/api/parts/${encodeURIComponent(id)}/`, { method: 'DELETE' })
}

export function importLegacyParts(items) {
  return request('/api/parts/import-legacy/', { method: 'POST', body: { items } })
}

export function getControlLogs(limit = 8) {
  return request(`/api/control/logs/?limit=${encodeURIComponent(limit)}`)
}

export function createControlLogs(items) {
  return request('/api/control/logs/', { method: 'POST', body: { items } })
}

export function getControlDevices() {
  return request('/api/control/devices/')
}

export function setControlDevice(id, on) {
  return request(`/api/control/devices/${encodeURIComponent(id)}/`, { method: 'PUT', body: { on } })
}
