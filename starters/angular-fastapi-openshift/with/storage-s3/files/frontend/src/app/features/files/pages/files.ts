import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { MatProgressBar } from '@angular/material/progress-bar';
import { MatTableModule } from '@angular/material/table';
import { StoredFile } from '../../../api/api';
import { Notice } from '../../../shared/ui/notice';
import { FilesStore } from '../data/files-store';

/** The screen that lists the files, adds one and gives them back. */
@Component({
  selector: 'app-files',
  imports: [DatePipe, DecimalPipe, MatButton, MatProgressBar, MatTableModule, Notice],
  providers: [FilesStore],
  styleUrl: './files.css',
  templateUrl: './files.html',
})
export class Files {
  protected readonly store = inject(FilesStore);
  protected readonly columns = ['name', 'size', 'created'];
  protected readonly sending = signal(false);
  protected readonly refused = signal('');

  constructor() {
    void this.store.load();
  }

  protected async add(chosen: HTMLInputElement): Promise<void> {
    const file = chosen.files?.[0];
    if (!file) return;
    this.refused.set('');
    this.sending.set(true);
    const problem = await this.store.add(file);
    this.sending.set(false);
    // Emptied, so that the same file can be chosen again.
    chosen.value = '';
    if (problem) this.refused.set(`${file.name} was not added: ${problem}`);
  }

  protected async save(file: StoredFile): Promise<void> {
    this.refused.set('');
    const problem = await this.store.save(file);
    if (problem) this.refused.set(`${file.name} was not downloaded: ${problem}`);
  }

  protected kilobytes(size: number): number {
    return Math.ceil(size / 1024);
  }
}
