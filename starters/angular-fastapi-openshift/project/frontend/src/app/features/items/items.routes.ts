import { Routes } from '@angular/router';

/** The screens about items. */
export const routes: Routes = [
  {
    path: '',
    title: 'Items',
    loadComponent: () => import('./pages/items').then((m) => m.Items),
  },
];
