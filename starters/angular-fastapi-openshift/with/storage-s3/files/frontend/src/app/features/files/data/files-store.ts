import { DOCUMENT, Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { Api, StoredFile, reason } from '../../../api/api';

/** The largest file, in bytes; the service has the same rule in `backend/app/domain/files.py`. */
export const SIZE_LIMIT = 10 * 1024 * 1024;

/** The files a screen shows, and what can be done with them. A screen provides its own. */
@Injectable()
export class FilesStore {
  private readonly api = inject(Api);
  private readonly document = inject(DOCUMENT);
  private readonly list = signal<StoredFile[]>([]);
  private readonly at = signal<'loading' | 'ready' | 'failed'>('loading');
  private readonly why = signal('');

  /** The files, oldest first. */
  readonly files = this.list.asReadonly();

  /** Whether they are being read, are there, or could not be read. */
  readonly state = this.at.asReadonly();

  /** Why they could not be read. */
  readonly problem = this.why.asReadonly();

  /** Read the files. A failure is told by `state` and `problem`. */
  async load(): Promise<void> {
    this.at.set('loading');
    try {
      this.list.set(await firstValueFrom(this.api.files()));
      this.at.set('ready');
    } catch (error) {
      this.why.set(reason(error));
      this.at.set('failed');
    }
  }

  /**
   * Store a file and show it in the list.
   *
   * @param file The file, as the person chose it.
   * @returns Why it was refused; empty when it was stored.
   */
  async add(file: File): Promise<string> {
    if (file.size > SIZE_LIMIT) {
      return 'a file has at most 10 MB';
    }
    try {
      const stored = await firstValueFrom(this.api.storeFile(file));
      this.list.update((files) => [...files, stored]);
      return '';
    } catch (error) {
      return reason(error);
    }
  }

  /**
   * Save a file on the person's machine.
   *
   * @param file Which one.
   * @returns Why it could not be; empty when the browser has it.
   */
  async save(file: StoredFile): Promise<string> {
    try {
      const address = URL.createObjectURL(await firstValueFrom(this.api.fileContent(file.id)));
      const link = this.document.createElement('a');
      link.href = address;
      link.download = file.name;
      link.click();
      // Later, because some browsers read the address after the click has returned.
      setTimeout(() => {
        URL.revokeObjectURL(address);
      }, 60_000);
      return '';
    } catch (error) {
      return reason(error);
    }
  }
}
