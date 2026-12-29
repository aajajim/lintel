import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { Api, Item, reason } from '../../../api/api';

/** Where the list stands. */
export type ListState = 'loading' | 'ready' | 'failed';

/** The items a screen shows, and what can be done with them. A screen provides its own. */
@Injectable()
export class ItemsStore {
  private readonly api = inject(Api);
  private readonly list = signal<Item[]>([]);
  private readonly at = signal<ListState>('loading');
  private readonly why = signal('');

  /** The items, oldest first. */
  readonly items = this.list.asReadonly();

  /** Whether they are being read, are there, or could not be read. */
  readonly state = this.at.asReadonly();

  /** Why they could not be read. */
  readonly problem = this.why.asReadonly();

  /** Read the items. A failure is told by `state` and `problem`. */
  async load(): Promise<void> {
    this.at.set('loading');
    try {
      this.list.set(await firstValueFrom(this.api.items()));
      this.at.set('ready');
    } catch (error) {
      this.why.set(reason(error));
      this.at.set('failed');
    }
  }

  /**
   * Create an item and show it in the list.
   *
   * @param name Its name.
   * @returns Why it was refused; empty when it was created.
   */
  async add(name: string): Promise<string> {
    try {
      const item = await firstValueFrom(this.api.createItem({ name }));
      this.list.update((items) => [...items, item]);
      return '';
    } catch (error) {
      return reason(error);
    }
  }
}
