import { describe, expect, it } from 'vitest'
import { MIN_PASSWORD_LENGTH, isValidEmail, isValidPhone, normalizePhone } from './validators'

describe('validators', () => {
  it('memvalidasi email', () => {
    expect(isValidEmail('andi@kostopia.id')).toBe(true)
    expect(isValidEmail('  putri@example.com ')).toBe(true)
    expect(isValidEmail('bukan-email')).toBe(false)
    expect(isValidEmail('a@b')).toBe(false)
    expect(isValidEmail('')).toBe(false)
  })

  it('menormalisasi nomor HP indonesia', () => {
    expect(normalizePhone('0812-3456-7890')).toBe('81234567890')
    expect(normalizePhone('+62 812 3456 7890')).toBe('81234567890')
    expect(normalizePhone('812')).toBe('812')
  })

  it('memvalidasi panjang nomor HP 9-13 digit setelah normalisasi', () => {
    expect(isValidPhone('081234567890')).toBe(true)
    expect(isValidPhone('08123456')).toBe(false)
    expect(isValidPhone('0812345678901234')).toBe(false)
  })

  it('menetapkan panjang minimal kata sandi 8', () => {
    expect(MIN_PASSWORD_LENGTH).toBe(8)
  })
})
