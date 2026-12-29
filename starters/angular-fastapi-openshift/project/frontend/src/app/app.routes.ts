import { Routes } from '@angular/router';
import { signedIn } from './core/signed-in';

/** Every screen is behind `signedIn`, except the one that signs in. */
export const routes: Routes = [
  {
    path: 'sign-in',
    title: 'Sign in',
    loadComponent: () => import('./features/sign-in/pages/sign-in').then((m) => m.SignIn),
  },
  {
    path: 'items',
    canActivate: [signedIn],
    loadChildren: () => import('./features/items/items.routes').then((m) => m.routes),
  },
  { path: '**', redirectTo: 'items' },
];
