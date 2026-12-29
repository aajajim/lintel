import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { routes } from '../app.routes';
import { sendAccessCode } from './send-access-code';
import { Session } from './session';

describe('Session', () => {
  let http: HttpClient;
  let service: HttpTestingController;
  let session: Session;
  let router: Router;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([sendAccessCode])),
        provideHttpClientTesting(),
        provideRouter(routes),
      ],
    });
    http = TestBed.inject(HttpClient);
    service = TestBed.inject(HttpTestingController);
    session = TestBed.inject(Session);
    router = TestBed.inject(Router);
  });

  it('sends the access code to our service and to nobody else', () => {
    session.start('secret');
    http.get('/api/items').subscribe();
    http.get('https://elsewhere.example/api/items').subscribe();
    const ours = service.expectOne('/api/items').request;
    const theirs = service.expectOne('https://elsewhere.example/api/items').request;
    expect(ours.headers.get('Authorization')).toBe('Bearer secret');
    expect(theirs.headers.has('Authorization')).toBe(false);
  });

  it('is closed when the service refuses the code', () => {
    session.start('old');
    http.get('/api/items').subscribe({ error: () => undefined });
    service.expectOne('/api/items').flush(null, { status: 401, statusText: 'no' });
    expect(session.open()).toBe(false);
  });

  it('sends whoever is not signed in to sign in, and remembers where they were going', async () => {
    await router.navigateByUrl('/items');
    expect(router.url).toBe('/sign-in?next=%2Fitems');
  });
});
