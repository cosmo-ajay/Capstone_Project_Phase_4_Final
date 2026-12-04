export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export interface Device {
  id: number
  device_id: string
  device_name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
  location: string
}

export interface DeviceInput {
  device_id: string
  device_name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
  location: string
}

export interface Analytics {
  generated_at: string
  by_type: { device_type: string; count: number }[]
  by_status: { status: string; count: number }[]
  devices_with_alerts: { device_id: string; alerts: number }[]
}

export interface DeviceQuery {
  search?: string
  status?: string
  device_type?: string
  limit: number
  offset: number
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

const TOKEN_KEY = 'netpulse.token'

export const tokenStore = {
  get: (): string | null => sessionStorage.getItem(TOKEN_KEY),
  set: (token: string) => sessionStorage.setItem(TOKEN_KEY, token),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  const token = tokenStore.get()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (init.body) headers.set('Content-Type', 'application/json')

  const response = await fetch(path, { ...init, headers })
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') message = body.detail
    } catch {
      // Non-JSON error body: keep the generic message.
    }
    throw new ApiError(response.status, message)
  }
  return response.json() as Promise<T>
}

export async function login(username: string, password: string): Promise<string> {
  const data = await request<{ access_token: string }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
  return data.access_token
}

export function fetchMe(): Promise<{ username: string; role: string }> {
  return request('/auth/me')
}

export function fetchDevices(query: DeviceQuery): Promise<Device[]> {
  const params = new URLSearchParams()
  if (query.search) params.set('search', query.search)
  if (query.status) params.set('status', query.status)
  if (query.device_type) params.set('device_type', query.device_type)
  params.set('limit', String(query.limit))
  params.set('offset', String(query.offset))
  return request(`/devices?${params.toString()}`)
}

export function createDevice(input: DeviceInput): Promise<Device> {
  return request('/devices', { method: 'POST', body: JSON.stringify(input) })
}

export function fetchAnalytics(): Promise<Analytics> {
  return request('/analytics/devices')
}
