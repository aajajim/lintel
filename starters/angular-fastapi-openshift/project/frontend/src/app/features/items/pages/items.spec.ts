import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Items } from './items';

const chair = { id: '1', name: 'chair', created_at: '2026-01-01T00:00:00Z' };

describe('Items', () => {
  let screen: ComponentFixture<Items>;
  let page: HTMLElement;
  let service: HttpTestingController;

  beforeEach(async () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(HttpTestingController);
    screen = TestBed.createComponent(Items);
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

  /** Type a name and send the form. */
  async function add(name: string): Promise<void> {
    const field = page.querySelector<HTMLInputElement>('input');
    if (!field) throw new Error('no field');
    field.value = name;
    field.dispatchEvent(new Event('input'));
    page.querySelector('form')?.dispatchEvent(new Event('submit'));
    await settle();
  }

  it('says that it is loading, then that there is nothing yet', async () => {
    expect(page.querySelector('mat-progress-bar')).not.toBeNull();
    service.expectOne('/api/items').flush([]);
    await settle();
    expect(page.textContent).toContain('There is no item yet');
  });

  it('says why it cannot load, and tries again', async () => {
    service.expectOne('/api/items').flush(null, { status: 503, statusText: 'down' });
    await settle();
    expect(page.querySelector('[role=alert]')?.textContent).toContain('does not answer');
    page.querySelector<HTMLButtonElement>('app-notice button')?.click();
    service.expectOne('/api/items').flush([chair]);
    await settle();
    expect(page.querySelector('td')?.textContent).toBe('chair');
  });

  it('refuses a blank name without asking the service', async () => {
    service.expectOne('/api/items').flush([]);
    await add('  ');
    expect(page.querySelector('mat-error')?.textContent).toBe('Give the item a name.');
  });

  it('keeps what was typed when the service refuses it, with the reason', async () => {
    service.expectOne('/api/items').flush([]);
    await add('chair');
    service
      .expectOne({ method: 'POST', url: '/api/items' })
      .flush({ detail: 'this name is taken' }, { status: 409, statusText: 'Conflict' });
    await settle();
    expect(page.querySelector('mat-error')?.textContent).toBe('this name is taken');
    expect(page.querySelector('input')?.value).toBe('chair');
  });

  it('shows a new item and empties the form', async () => {
    service.expectOne('/api/items').flush([]);
    await add('chair');
    service.expectOne({ method: 'POST', url: '/api/items' }).flush(chair);
    await settle();
    expect(page.querySelector('td')?.textContent).toBe('chair');
    expect(page.querySelector('input')?.value).toBe('');
  });
});
