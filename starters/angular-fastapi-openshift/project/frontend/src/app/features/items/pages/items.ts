import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormField, FormRoot, form, maxLength, validate } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';
import { MatError, MatFormField, MatInput, MatLabel } from '@angular/material/input';
import { MatProgressBar } from '@angular/material/progress-bar';
import { MatTableModule } from '@angular/material/table';
import { Notice } from '../../../shared/ui/notice';
import { ItemsStore } from '../data/items-store';

/** The longest name; the service has the same rule in `backend/app/domain/items.py`. */
const NAME_LIMIT = 100;

/** The screen that lists the items and creates one. */
@Component({
  selector: 'app-items',
  imports: [
    DatePipe,
    FormField,
    FormRoot,
    MatButton,
    MatError,
    MatFormField,
    MatInput,
    MatLabel,
    MatProgressBar,
    MatTableModule,
    Notice,
  ],
  providers: [ItemsStore],
  styleUrl: './items.css',
  templateUrl: './items.html',
})
export class Items {
  protected readonly store = inject(ItemsStore);
  protected readonly columns = ['name', 'created'];
  private readonly entry = signal({ name: '' });

  protected readonly entryForm = form(
    this.entry,
    (path) => {
      validate(path.name, ({ value }) =>
        value().trim() ? null : { kind: 'blank', message: 'Give the item a name.' },
      );
      maxLength(path.name, NAME_LIMIT, {
        message: `A name has at most ${NAME_LIMIT} characters.`,
      });
    },
    {
      submission: {
        action: async (field) => {
          const problem = await this.store.add(this.entry().name);
          if (problem) {
            // What was typed stays, with the service's reason beside it.
            return { kind: 'refused', message: problem, fieldTree: field.name };
          }
          field().reset({ name: '' });
          return null;
        },
      },
    },
  );

  constructor() {
    void this.store.load();
  }
}
