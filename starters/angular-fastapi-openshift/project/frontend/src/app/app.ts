import { Component, inject } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { MatToolbar } from '@angular/material/toolbar';
import { Router, RouterOutlet } from '@angular/router';
import { Session } from './core/session';

/** The frame around every screen: the bar at the top, and the screen below it. */
@Component({
  selector: 'app-root',
  imports: [MatButton, MatToolbar, RouterOutlet],
  styleUrl: './app.css',
  template: `
    <mat-toolbar role="banner">
      <span class="name">starter-app</span>
      @if (session.open()) {
        <button matButton type="button" (click)="signOut()">Sign out</button>
      }
    </mat-toolbar>
    <main><router-outlet /></main>
  `,
})
export class App {
  protected readonly session = inject(Session);
  private readonly router = inject(Router);

  protected signOut(): void {
    this.session.close();
    void this.router.navigateByUrl('/sign-in');
  }
}
