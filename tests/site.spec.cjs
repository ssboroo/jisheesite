// Browser smoke tests for the original static KHAN demo.
const { test, expect } = require('@playwright/test');

test('catalogue, filters, comparison, saved apartment, finance and demo inquiry', async ({ page }) => {
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('/');
  await expect(page.locator('#catalog-count')).toContainText('36 байр');
  await expect(page.locator('#hero-choose')).toBeVisible();
  await expect(page.locator('#experience')).not.toHaveClass(/is-exploring/);
  await page.locator('#hero-choose').click();
  await expect(page.locator('#experience')).toHaveClass(/is-exploring/);
  await expect(page.locator('#floors button')).toHaveCount(12);
  await expect(page.locator('#catalog-grid .catalog-card')).toHaveCount(6);
  await page.locator('#filter-rooms').selectOption('2');
  await expect(page.locator('#catalog-count')).toContainText('12 байр');
  await page.locator('#filter-status').selectOption('available');
  await page.locator('#catalog-grid .catalog-card').first().getByRole('button', { name: 'Харьцуулах', exact: true }).click();
  await expect(page.locator('#compare-wrap')).toBeVisible();
  await page.locator('#clear-compare').click();
  await expect(page.locator('#compare-wrap')).toBeHidden();
  await page.locator('#filter-reset').click();
  await page.locator('#floors button').filter({hasText:/^01$/}).click();
  await expect(page.locator('#floor-title')).toContainText('1-р давхар');
  await page.locator('#units .unit').first().click();
  await expect(page.locator('#selected-unit')).toHaveText('A-101');
  await page.locator('#save-unit').click();
  await expect(page.locator('#show-saved')).toContainText('(1)');
  await page.locator('#interest').fill('0');
  await expect(page.locator('#monthly')).not.toBeEmpty();
  await page.locator('#inquiry input[name="name"]').fill('Demo QA');
  await page.locator('#inquiry input[name="phone"]').fill('99999999');
  await page.locator('#store-request').check();
  await page.locator('#submit-inquiry').click();
  await expect(page.locator('#form-result')).toContainText('Демо бүртгэл');
  await expect(page.locator('#request-log')).toContainText('A-101');
  await page.reload();
  await page.locator('#hero-choose').click();
  await expect(page.locator('#show-saved')).toContainText('(1)');
  await expect(page.locator('#request-log')).toContainText('A-101');
  expect(errors).toEqual([]);
});

test('3D viewer, day/night, interior and camera controls', async ({ page }) => {
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('data-render-ready','webgl',{timeout:30000});
  await expect(page.locator('#stage canvas')).toBeVisible();
  await page.screenshot({path:'test-results/khan-cinematic-hero.png'});
  await page.locator('#hero-choose').click();
  await page.locator('#camera-aerial').click();
  await page.locator('[data-light="100"]').click();
  await expect(page.locator('#light-value')).toHaveText('23:00');
  await page.locator('#interior').click();
  await expect(page.locator('#room-tools')).toBeVisible();
  await page.locator('[data-room="living"]').click();
  await expect(page.locator('[data-room="living"]')).toHaveAttribute('aria-pressed','true');
  await page.locator('#exterior').click();
  await page.locator('#camera-tour').click();
  await expect(page.locator('#camera-tour')).toHaveAttribute('aria-pressed','true');
  await page.locator('#camera-tour').click();
  await expect(page.locator('#camera-tour')).toHaveAttribute('aria-pressed','false');
  await page.locator('#quality').selectOption('low');
  await page.locator('#reset').click();
  expect(errors).toEqual([]);
  await page.screenshot({path:'test-results/khan-desktop.png',fullPage:true});
});

test('mobile and WebGL/local library fallback',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.route('**/assets/vendor/three.min.js',route=>route.abort());
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('data-render-ready','fallback');
  await expect(page.locator('#fallback')).toBeVisible();
  await page.locator('#hero-choose').click();
  await expect(page.locator('#interior')).toBeDisabled();
  await expect(page.locator('#catalog-count')).toContainText('36 байр');
  await page.locator('#filter-rooms').selectOption('3');
  await expect(page.locator('#catalog-count')).toContainText('12 байр');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBeTruthy();
  await page.screenshot({path:'test-results/khan-mobile-fallback.png',fullPage:true});
});

test('reference-style chapters and rendered-sequence controls',async({page})=>{
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  // Deterministic fixture for UI behavior; actual Blender frames are verified by render CI.
  await page.route('**/assets/renders/manifest.json',r=>r.fulfill({json:{groups:{tower:36,garden:24,'home-1':12,'home-2':12,'home-3':12,walk:14},cameraPositions:110,frames:220}}));
  await page.route('**/assets/renders/*.jpg',r=>r.fulfill({contentType:'image/png',body:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jQ2sAAAAASUVORK5CYII=','base64')}));
  await page.goto('/');
  await expect(page.locator('[data-sequence]')).toHaveCount(4);
  await expect(page.locator('#floor-preview-buttons button')).toHaveCount(12);
  await expect(page.locator('#plan-grid .plan-card')).toHaveCount(3);
  await page.locator('#floor-preview-filter').selectOption('1');
  await expect(page.locator('#floor-preview-list button')).toHaveCount(1);
  const tower=page.locator('#architecture');
  await tower.scrollIntoViewIfNeeded();
  await expect(tower.locator('.frame-next')).toBeEnabled();
  await expect(tower.locator('.frame-gold')).toBeVisible();
  await tower.locator('.frame-next').click();
  await expect(tower.locator('.frame-number')).toHaveText('2 / 36');
  await tower.locator('.frame-light').fill('100');
  await expect(tower.locator('.frame-night')).toHaveCSS('opacity','1');
  const homes=page.locator('#homes');
  await homes.scrollIntoViewIfNeeded();
  await homes.locator('.frame-group').selectOption('home-2');
  await expect(homes.locator('.frame-number')).toHaveText('1 / 12');
  await expect(homes.locator('.frame-gold')).toHaveAttribute('src',/home-2-gold-00/);
  expect(errors).toEqual([]);
});
