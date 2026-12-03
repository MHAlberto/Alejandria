import { expect, test, type Page } from '@playwright/test';
import type { Job } from '../src/api';

async function scannedPdf(page: Page) {
  const jpeg = await page.evaluate(() => {
    const canvas = document.createElement('canvas');
    canvas.width = 1000;
    canvas.height = 1230;
    const ctx = canvas.getContext('2d')!;
    ctx.fillStyle = 'white';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = 'black';
    ctx.font = 'bold 48px serif';
    ctx.fillText('Archivo de prueba', 100, 160);
    ctx.font = '36px serif';
    ctx.fillText('La memoria de una ciudad.', 100, 240);
    ctx.fillText('Una página para verificar la transcripción.', 100, 310);
    return canvas.toDataURL('image/jpeg').split(',')[1];
  });
  const raster = Buffer.from(jpeg, 'base64');
  const draw = 'q 500 0 0 615 0 0 cm /Im0 Do Q';
  const objects = [
    Buffer.from('<< /Type /Catalog /Pages 2 0 R >>'),
    Buffer.from('<< /Type /Pages /Kids [3 0 R] /Count 1 >>'),
    Buffer.from('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 615] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>'),
    Buffer.concat([Buffer.from('<< /Type /XObject /Subtype /Image /Width 1000 /Height 1230 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' + raster.length + ' >>\nstream\n'), raster, Buffer.from('\nendstream')]),
    Buffer.from('<< /Length ' + draw.length + ' >>\nstream\n' + draw + '\nendstream'),
  ];
  const buffers = [Buffer.from('%PDF-1.4\n')];
  const offsets: number[] = [];
  objects.forEach((object, index) => {
    offsets.push(buffers.reduce((length, buffer) => length + buffer.length, 0));
    buffers.push(Buffer.from((index + 1) + ' 0 obj\n'), object, Buffer.from('\nendobj\n'));
  });
  const xref = buffers.reduce((length, buffer) => length + buffer.length, 0);
  const table = offsets.map(offset => ('0000000000' + offset).slice(-10) + ' 00000 n \n').join('');
  buffers.push(Buffer.from('xref\n0 6\n0000000000 65535 f \n' + table + 'trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n' + xref + '\n%%EOF\n'));
  return Buffer.concat(buffers);
}

test('importa escaneo, ejecuta OCR, revisa Markdown y publica', async ({ page, request }) => {
  await page.goto('/digitalizar');
  const payload = await scannedPdf(page);
  const imported = page.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/api/v1/books'));
  await page.locator('input[type=file]').setInputFiles({ name: 'archivo-prueba.pdf', mimeType: 'application/pdf', buffer: payload });
  await page.getByRole('textbox', { name: 'Título' }).fill('Archivo de prueba E2E');
  await page.getByRole('button', { name: 'Importar PDF', exact: true }).click();
  const upload = await imported;
  expect(upload.status()).toBe(201);
  const book = (await upload.json()).id;
  const api = '/api/v1/books/' + book;
  await expect(page.getByRole('heading', { name: 'Archivo de prueba E2E' })).toBeVisible();
  await expect.poll(() => page.getByAltText('Escaneo de la página 1').evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);
  await page.getByText('Agregar capítulo').click();
  await page.locator('input[name=title]').fill('Capítulo de prueba');
  await page.getByRole('button', { name: 'Guardar capítulo' }).click();
  await page.getByRole('button', { name: 'Capítulo de prueba' }).click();
  await page.getByRole('button', { name: 'Ejecutar OCR' }).click();
  await expect(page.getByText('La memoria de una ciudad.', { exact: false })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'Generar Markdown' }).click();
  const editor = page.locator('.cm-content');
  await expect(editor).toContainText('Archivo de prueba');
  await editor.press('Control+End');
  await editor.press('Enter');
  await page.keyboard.insertText('Corrección editorial verificada.');
  await page.getByRole('button', { name: 'Guardar revisión' }).click();
  await expect.poll(async () => (await (await request.get(api + '/manuscript')).json()).markdown).toContain('Corrección editorial verificada.');
  await page.getByRole('textbox', { name: 'Revisor' }).fill('Editor de prueba');
  await page.getByRole('button', { name: 'Aprobar revisión' }).click();
  await expect(page.getByText('Revisión aprobada')).toBeVisible();
  const editorUrl = page.url();
  await page.goto('/exportaciones?book=' + book);
  const templatePicker = page.getByLabel('Plantilla');
  await expect(templatePicker).toHaveValue('epub-sigil');
  await page.getByLabel('Formato').selectOption('pdf');
  await expect(templatePicker).toHaveValue('typst-a5');
  await expect(templatePicker.locator('option[value="epub-sigil"]')).toHaveCount(0);
  const formats = ['epub', 'pdf', 'searchable'];
  const queued = await Promise.all(formats.map(async format => {
    const response = await request.post(api + '/exports', { data: { format, final: format !== 'searchable' } });
    expect(response.status()).toBe(202);
    const job = await response.json() as Job;
    const expectedTemplate = { epub: 'epub-sigil', pdf: 'typst-a5', searchable: null };
    expect(job.params).toHaveProperty('template', expectedTemplate[format as keyof typeof expectedTemplate]);
    return job;
  }));
  await Promise.all(queued.map(async ({id}, index) => {
    await expect.poll(async () => {
      const job: Job = await (await request.get('/api/v1/jobs/' + id)).json();
      if (job.state === 'failed') throw new Error(job.error || 'Falló la exportación');
      return job.state;
    }, { timeout: 90_000 }).toBe('completed');
    const file = await request.get(api + '/exports/' + id + '/download');
    expect(file.ok()).toBeTruthy();
    expect((await file.body()).subarray(0, formats[index] === 'epub' ? 2 : 4).toString()).toBe(formats[index] === 'epub' ? 'PK' : '%PDF');
  }));
  await page.goto(editorUrl);
  await expect(editor).toContainText('Corrección editorial verificada.');
});

test('muestra los errores de red y conserva el tema', async ({ page }) => {
  await page.route('**/api/v1/books', route => route.fulfill({ status: 503, json: { detail: 'Biblioteca en recuperación' } }));
  await page.goto('/biblioteca');
  await expect(page.getByRole('alert')).toContainText('Biblioteca en recuperación');
  await page.getByRole('button', { name: 'Activar modo oscuro' }).click();
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
});
