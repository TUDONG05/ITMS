import { EMPTY, Observable, defer, expand, map, reduce } from 'rxjs';
import type { Row } from 'write-excel-file/browser';

type ExcelValue = string | number | boolean | null | undefined;

export interface ExcelColumn<T> {
  header: string;
  value: (item: T) => ExcelValue;
}

export const applicationExcelStatus = {
  PENDING: 'Chờ duyệt',
  APPROVED: 'Đã phê duyệt',
  REJECTED: 'Bị từ chối',
};

export function quizResultLabel(passed?: boolean | null): string {
  if (passed == null) return 'Chưa có kết quả';
  return passed ? 'Đạt' : 'Chưa đạt';
}

interface ExportPage<T> {
  items: T[];
  total: number;
}

export function loadExportPages<T>(
  fetchPage: (skip: number, limit: number) => Observable<ExportPage<T>>,
): Observable<T[]> {
  const limit = 100;
  const pageAt = (skip: number) =>
    fetchPage(skip, limit).pipe(map((page) => ({ ...page, next: skip + page.items.length })));

  return defer(() =>
    pageAt(0).pipe(
      expand((page) => {
        if (page.next >= page.total) return EMPTY;
        if (!page.items.length) throw new Error('Incomplete export page.');
        return pageAt(page.next);
      }),
      reduce((items, page) => {
        items.push(...page.items);
        return items;
      }, [] as T[]),
    ),
  );
}

const vietnamDateTime = new Intl.DateTimeFormat('vi-VN', {
  timeZone: 'Asia/Ho_Chi_Minh',
  dateStyle: 'short',
  timeStyle: 'short',
});

export function excelDate(value?: string | null): string {
  if (!value) return '';
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return value.split('-').reverse().join('/');
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : vietnamDateTime.format(date);
}

export async function saveExcel<T>(
  fileName: string,
  sheetName: string,
  items: readonly T[],
  columns: readonly ExcelColumn<T>[],
): Promise<void> {
  const { default: writeXlsxFile } = await import('write-excel-file/browser');
  const rows: Row[] = [
    columns.map(({ header }) => ({
      value: header,
      fontWeight: 'bold',
      backgroundColor: '#eaf1fb',
    })),
    ...items.map((item) => columns.map((column) => column.value(item))),
  ];
  await writeXlsxFile(rows, {
    sheet: sheetName,
    stickyRowsCount: 1,
    columns: columns.map(({ header }) => ({ width: Math.max(18, header.length + 4) })),
  }).toFile(`${fileName}.xlsx`);
}
