/**
 * E2E Tests — Authentication Flow
 *
 * Covers:
 *   1. Login page renders correctly
 *   2. Form validation (empty submit)
 *   3. Invalid credentials show error
 *   4. Unauthenticated access to /chat redirects to /login (or shows login)
 *   5. UI elements accessibility checks
 */

import { test, expect } from '@playwright/test';

const BASE = process.env.PLAYWRIGHT_BASE_URL || 'http://localhost:5173';

test.describe('Authentication Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(`${BASE}/login`);
  });

  // ── 1. Page renders ────────────────────────────────────────────────────────
  test('login page renders with email and password fields', async ({ page }) => {
    await expect(page).toHaveTitle(/DocMind/i);

    // At least one email input
    const emailInput = page.locator('input[type="email"], input[name="email"]').first();
    await expect(emailInput).toBeVisible();

    // Password input
    const passwordInput = page.locator('input[type="password"]').first();
    await expect(passwordInput).toBeVisible();

    // Submit button
    const submitBtn = page.locator('button[type="submit"]').first();
    await expect(submitBtn).toBeVisible();
  });

  // ── 2. Form validation ─────────────────────────────────────────────────────
  test('shows validation error when submitting empty form', async ({ page }) => {
    const submitBtn = page.locator('button[type="submit"]').first();
    await submitBtn.click();

    // HTML5 required validation or custom error message
    const emailInput = page.locator('input[type="email"], input[name="email"]').first();
    const validationMsg = await emailInput.evaluate((el) => el.validationMessage);
    // Either native validation triggered OR a visible error element
    const hasNativeError = validationMsg !== '';
    const hasCustomError = await page.locator('[data-testid="error-message"], .error, [role="alert"]').count() > 0;
    expect(hasNativeError || hasCustomError).toBeTruthy();
  });

  // ── 3. Wrong credentials ───────────────────────────────────────────────────
  test('shows error with invalid credentials', async ({ page }) => {
    const emailInput    = page.locator('input[type="email"], input[name="email"]').first();
    const passwordInput = page.locator('input[type="password"]').first();
    const submitBtn     = page.locator('button[type="submit"]').first();

    await emailInput.fill('fake@example.com');
    await passwordInput.fill('wrongpassword123');
    await submitBtn.click();

    // Wait for error to appear (Firebase auth is async)
    const errorEl = page.locator('[role="alert"], .error, [data-testid="auth-error"]').first();
    await expect(errorEl).toBeVisible({ timeout: 15_000 });
  });

  // ── 4. Protected route redirect ────────────────────────────────────────────
  test('unauthenticated user visiting /chat sees login UI', async ({ page }) => {
    await page.goto(`${BASE}/chat`);
    // Should redirect to /login or render a login prompt
    await expect(page).toHaveURL(new RegExp('/login|/chat'), { timeout: 8_000 });
    // Either way, the main chat textarea should NOT be present
    // (i.e., the chat input should be gated behind login)
    const loginPresent = await page.locator('input[type="email"]').count();
    const chatPresent  = await page.locator('[data-testid="chat-input"]').count();
    expect(loginPresent > 0 || chatPresent === 0).toBeTruthy();
  });

  // ── 5. Accessibility ──────────────────────────────────────────────────────
  test('login page has no obvious a11y issues (label/input pairing)', async ({ page }) => {
    const inputs = await page.locator('input').all();
    for (const input of inputs) {
      // Each input should have an id or aria-label or be wrapped in a label
      const id        = await input.getAttribute('id');
      const ariaLabel = await input.getAttribute('aria-label');
      const placeholder = await input.getAttribute('placeholder');
      // At least one identifying attribute
      expect(id || ariaLabel || placeholder).toBeTruthy();
    }
  });
});
