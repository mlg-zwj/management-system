import Cookies from 'js-cookie'

const TokenKey = 'Admin-Token'
const TokenExpires = 30
const TokenCookieOptions = { expires: TokenExpires, path: '/' }
let memoryToken = ''

function getStorageToken(storage) {
  try {
    return storage?.getItem(TokenKey) || ''
  } catch (e) {
    return ''
  }
}

function setStorageToken(storage, token) {
  try {
    storage?.setItem(TokenKey, token)
  } catch (e) {}
}

function removeStorageToken(storage) {
  try {
    storage?.removeItem(TokenKey)
  } catch (e) {}
}

export function getToken() {
  return Cookies.get(TokenKey) || getStorageToken(localStorage) || getStorageToken(sessionStorage) || memoryToken
}

export function setToken(token) {
  memoryToken = token
  setStorageToken(localStorage, token)
  setStorageToken(sessionStorage, token)
  return Cookies.set(TokenKey, token, TokenCookieOptions)
}

export function removeToken() {
  memoryToken = ''
  removeStorageToken(localStorage)
  removeStorageToken(sessionStorage)
  return Cookies.remove(TokenKey, { path: '/' })
}
