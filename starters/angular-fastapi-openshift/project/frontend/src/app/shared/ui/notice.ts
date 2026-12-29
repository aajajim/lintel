import { Component, input, output } from '@angular/core';
import { MatButton } from '@angular/material/button';

/**
 * Says that something failed, aloud too, and offers to try again.
 *
 * @example
 * <app-notice [text]="problem()" (again)="load()" />
 */
@Component({
  selector: 'app-notice',
  imports: [MatButton],
  styleUrl: './notice.css',
  template: `
    <p role="alert">{{ text() }}</p>
    <button matButton="outlined" type="button" (click)="again.emit()">Try again</button>
  `,
})
export class Notice {
  /** What failed, in a sentence. */
  readonly text = input.required<string>();

  /** The person wants to try again. */
  readonly again = output();
}
