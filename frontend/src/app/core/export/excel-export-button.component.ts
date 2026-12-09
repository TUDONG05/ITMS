import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  inject,
  input,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NzButtonModule } from 'ng-zorro-antd/button';
import { NzMessageService } from 'ng-zorro-antd/message';
import { Observable, firstValueFrom } from 'rxjs';
import { ExcelColumn, saveExcel } from './excel-export';

@Component({
  selector: 'app-excel-export-button',
  imports: [NzButtonModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <button
      nz-button
      type="button"
      [nzLoading]="exporting()"
      [disabled]="disabled() || (!loadRows() && !rows().length)"
      (click)="export()"
    >
      Xuất Excel
    </button>
  `,
  styles: ':host { display: inline-block; margin-block-end: 0.5rem; }',
})
export class ExcelExportButtonComponent<T> {
  readonly fileName = input.required<string>();
  readonly sheetName = input.required<string>();
  readonly columns = input.required<readonly ExcelColumn<T>[]>();
  readonly rows = input<readonly T[]>([]);
  readonly loadRows = input<(() => Observable<T[]>) | undefined>();
  readonly disabled = input(false);
  protected readonly exporting = signal(false);
  private readonly message = inject(NzMessageService);
  private readonly destroyRef = inject(DestroyRef);

  protected async export(): Promise<void> {
    if (this.exporting() || this.disabled()) return;
    this.exporting.set(true);
    const load = this.loadRows();
    try {
      const rows = load
        ? await firstValueFrom(load().pipe(takeUntilDestroyed(this.destroyRef)))
        : this.rows();
      if (!rows.length) {
        this.message.info('Không có dữ liệu để xuất.');
        return;
      }
      await saveExcel(this.fileName(), this.sheetName(), rows, this.columns());
    } catch {
      if (!this.destroyRef.destroyed) this.message.error('Không thể xuất Excel. Vui lòng thử lại.');
    } finally {
      this.exporting.set(false);
    }
  }
}
