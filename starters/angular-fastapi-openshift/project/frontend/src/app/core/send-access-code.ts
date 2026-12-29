import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';
import { Session } from './session';

/**
 * Send the access code with each request to our own service, and to nobody else.
 *
 * When the service refuses the code of an open session, the session is closed
 * and the sign-in screen opens.
 *
 * @param request The request about to leave.
 * @param next What sends it.
 * @returns The answer.
 */
export const sendAccessCode: HttpInterceptorFn = (request, next) => {
  const session = inject(Session);
  const router = inject(Router);
  if (!request.url.startsWith('/api/') || !session.open()) {
    return next(request);
  }
  const headers = request.headers.set('Authorization', `Bearer ${session.code()}`);
  return next(request.clone({ headers })).pipe(
    tap({
      error: (error: unknown) => {
        if (error instanceof HttpErrorResponse && error.status === 401) {
          session.close();
          void router.navigate(['/sign-in'], { queryParams: { next: router.url } });
        }
      },
    }),
  );
};
