import { Component, inject, input, signal } from '@angular/core';
import { FormField, FormRoot, form, required } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';
import { MatError, MatFormField, MatInput, MatLabel } from '@angular/material/input';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { Api, reason } from '../../../api/api';
import { Session } from '../../../core/session';

/** The screen that asks for the access code, and tries it on the service. */
@Component({
  selector: 'app-sign-in',
  imports: [FormField, FormRoot, MatButton, MatError, MatFormField, MatInput, MatLabel],
  styleUrl: './sign-in.css',
  template: `
    <h1>Sign in</h1>
    <form [formRoot]="entryForm">
      <mat-form-field>
        <mat-label>Access code</mat-label>
        <input matInput type="password" autocomplete="off" [formField]="entryForm.code" />
        @for (error of entryForm.code().errors(); track error.kind) {
          <mat-error>{{ error.message }}</mat-error>
        }
      </mat-form-field>
      <button matButton="filled" type="submit" [disabled]="entryForm().submitting()">
        Sign in
      </button>
    </form>
  `,
})
export class SignIn {
  /** The address to open afterwards, from the query of this screen's own address. */
  readonly next = input<string>();

  private readonly api = inject(Api);
  private readonly session = inject(Session);
  private readonly router = inject(Router);
  private readonly entry = signal({ code: '' });

  protected readonly entryForm = form(
    this.entry,
    (path) => {
      required(path.code, { message: 'Type the access code.' });
    },
    {
      submission: {
        action: async (field) => {
          const code = this.entry().code.trim();
          try {
            await firstValueFrom(this.api.items(code));
          } catch (error) {
            return { kind: 'refused', message: reason(error), fieldTree: field.code };
          }
          this.session.start(code);
          await this.router.navigateByUrl(this.next() ?? '/');
          return null;
        },
      },
    },
  );
}
