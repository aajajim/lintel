import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { SIZE_LIMIT } from '../data/files-store';
import { Files } from './files';

const report = {
  id: '1',
  name: 'report.pdf',
  size: 2000,
  content_type: 'application/pdf',
  created_at: '2026-01-01T00:00:00Z',
};
const store = { method: 'POST', url: '/api/files?name=report.pdf' };

describe('Files', () => {
  let screen: ComponentFixture<Files>;
  let page: HTMLElement;
  let service: HttpTestingController;

  beforeEach(async () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(HttpTestingController);
    screen = TestBed.createComponent(Files);
    page = screen.nativeElement as HTMLElement;
    screen.autoDetectChanges();
    await Promise.resolve();
  });

  afterEach(() => {
    service.verify();
  });

  /** Wait until every answer has reached the page. */
  async function settle(): Promise<void> {
    await new Promise((done) => setTimeout(done));
    await screen.whenStable();
  }

  /** Choose a file, as the browser's own window would. */
  async function choose(file: File): Promise<void> {
    const field = page.querySelector<HTMLInputElement>('input[type=file]');
    if (!field) throw new Error('no field');
    Object.defineProperty(field, 'files', { value: [file], configurable: true });
    field.dispatchEvent(new Event('change'));
    await settle();
  }

  it('says that it is loading, then that there is nothing yet', async () => {
    expect(page.querySelector('mat-progress-bar')).not.toBeNull();
    service.expectOne('/api/files').flush([]);
    await settle();
    expect(page.textContent).toContain('There is no file yet');
  });

  it('says why it cannot load, and tries again', async () => {
    service.expectOne('/api/files').flush(null, { status: 503, statusText: 'down' });
    await settle();
    expect(page.querySelector('app-notice')?.textContent).toContain('does not answer');
    page.querySelector<HTMLButtonElement>('app-notice button')?.click();
    service.expectOne('/api/files').flush([report]);
    await settle();
    expect(page.querySelector('td')?.textContent).toContain('report.pdf');
  });

  it('sends the file as it is and shows it', async () => {
    service.expectOne('/api/files').flush([]);
    const file = new File(['%PDF-'], 'report.pdf');
    await choose(file);
    expect(page.querySelector('[aria-label="Sending the file"]')).not.toBeNull();
    const sent = service.expectOne(store);
    expect(sent.request.body).toBe(file);
    sent.flush(report);
    await settle();
    expect(page.querySelector('table')?.textContent).toContain('2 KB');
    expect(page.querySelector('[aria-label="Sending the file"]')).toBeNull();
  });

  it('says why the service refused a file', async () => {
    service.expectOne('/api/files').flush([]);
    await choose(new File(['MZ'], 'report.pdf'));
    service
      .expectOne(store)
      .flush({ detail: 'only PDF' }, { status: 422, statusText: 'Unprocessable' });
    await settle();
    expect(page.querySelector('.refused')?.textContent).toBe('report.pdf was not added: only PDF');
  });

  it('refuses a file that is too large without sending it', async () => {
    service.expectOne('/api/files').flush([]);
    await choose(new File([new Uint8Array(SIZE_LIMIT + 1)], 'big.pdf'));
    expect(page.querySelector('.refused')?.textContent).toContain('at most 10 MB');
  });

  it('says so when a file cannot be downloaded', async () => {
    service.expectOne('/api/files').flush([report]);
    await settle();
    page.querySelector<HTMLButtonElement>('td button')?.click();
    service.expectOne('/api/files/1/content').flush(null, { status: 503, statusText: 'down' });
    await settle();
    expect(page.querySelector('.refused')?.textContent).toContain('was not downloaded');
  });
});
