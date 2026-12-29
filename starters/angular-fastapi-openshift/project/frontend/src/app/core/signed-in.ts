import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Session } from './session';

/**
 * Let a screen open only for someone signed in; send anyone else to sign in.
 *
 * It spares a person a useless screen. What protects the data is the service,
 * which checks every request.
 *
 * @param _route The screen asked for.
 * @param state Its address, to come back to.
 * @returns True, or the address of the sign-in screen.
 */
export const signedIn: CanActivateFn = (_route, state) =>
  inject(Session).open() ||
  inject(Router).createUrlTree(['/sign-in'], { queryParams: { next: state.url } });
