import { Routes } from '@angular/router';

/** The screens about files. */
export const routes: Routes = [
  {
    path: '',
    title: 'Files',
    loadComponent: () => import('./pages/files').then((m) => m.Files),
  },
];
