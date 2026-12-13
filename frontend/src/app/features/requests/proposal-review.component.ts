import { DatePipe } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { NzButtonModule } from 'ng-zorro-antd/button';
import { NzCardModule } from 'ng-zorro-antd/card';
import { NzInputModule } from 'ng-zorro-antd/input';
import { NzMessageService } from 'ng-zorro-antd/message';
import { NzModalModule } from 'ng-zorro-antd/modal';
import { NzSelectModule } from 'ng-zorro-antd/select';
import { NzTableModule } from 'ng-zorro-antd/table';
import { NzTagModule } from 'ng-zorro-antd/tag';
import { EMPTY, catchError, finalize, switchMap } from 'rxjs';

import {
  InternshipRequest,
  InternshipService,
  RequestStatus,
  RequestType,
  ReviewRequestPayload,
} from '../../core/api/internship.service';
import { ExcelExportButtonComponent } from '../../core/export/excel-export-button.component';
import { ExcelColumn, excelDate } from '../../core/export/excel-export';

@Component({
  selector: 'app-proposal-review',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    ExcelExportButtonComponent,
    DatePipe,
    FormsModule,
    NzButtonModule,
    NzCardModule,
    NzInputModule,
    NzModalModule,
    NzSelectModule,
    NzTableModule,
    NzTagModule,
  ],
  templateUrl: './proposal-review.component.html',
  styles: `
    .filters {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-bottom: 16px;
    }

    .filter {
      display: grid;
      gap: 6px;
      width: min(100%, 200px);
    }

    .details {
      display: grid;
      grid-template-columns: max-content minmax(0, 1fr);
      gap: 8px 16px;
    }

    .details dd {
      margin: 0;
      overflow-wrap: anywhere;
      white-space: pre-wrap;
    }

    .review-note {
      display: block;
      margin-top: 16px;
    }

    .review-note textarea {
      margin-top: 6px;
    }

    @media (max-width: 480px) {
      .details {
        grid-template-columns: minmax(0, 1fr);
      }
    }
  `,
})
export class ProposalReviewComponent implements OnInit {
  protected readonly proposalExcelColumns: readonly ExcelColumn<InternshipRequest>[] = [
    { header: 'Thực tập sinh', value: (row) => row.intern_name ?? row.intern_email },
    { header: 'Đợt thực tập', value: (row) => row.internship_name },
    { header: 'Người đề xuất', value: (row) => row.mentor_name },
    { header: 'Loại đề xuất', value: (row) => this.types[row.type] },
    { header: 'Ngày gửi', value: (row) => excelDate(row.created_at) },
    { header: 'Trạng thái', value: (row) => this.statuses[row.status].label },
    { header: 'Ngày kết thúc đề xuất', value: (row) => excelDate(row.requested_end_date) },
    { header: 'Lý do', value: (row) => row.reason },
    { header: 'Ghi chú duyệt', value: (row) => row.review_note },
  ];

  private readonly internshipService = inject(InternshipService);
  private readonly message = inject(NzMessageService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly refreshCount = signal(0);
  private readonly proposals = signal<InternshipRequest[]>([]);
  protected readonly loading = signal(false);
  protected readonly loadFailed = signal(false);
  protected readonly submitting = signal(false);
  protected readonly selected = signal<InternshipRequest | null>(null);
  protected readonly statusFilter = signal<RequestStatus | ''>('PENDING');
  protected readonly typeFilter = signal<RequestType | ''>('');
  protected reviewNote = '';

  private readonly filters = toObservable(
    computed(() => ({
      status: this.statusFilter(),
      type: this.typeFilter(),
      refreshCount: this.refreshCount(),
    })),
  );

  protected readonly types: Record<RequestType, string> = {
    EXTEND: 'Gia hạn',
    STOP: 'Dừng thực tập',
    COMPLETE: 'Hoàn thành thực tập',
  };

  protected readonly statuses: Record<RequestStatus, { label: string; color: string }> = {
    PENDING: { label: 'Chờ duyệt', color: 'orange' },
    APPROVED: { label: 'Đã duyệt', color: 'green' },
    REJECTED: { label: 'Đã từ chối', color: 'red' },
  };

  protected readonly filteredProposals = computed(() => {
    const status = this.statusFilter();
    const type = this.typeFilter();
    return this.proposals().filter((proposal) => {
      return (!status || proposal.status === status) && (!type || proposal.type === type);
    });
  });

  ngOnInit(): void {
    this.filters
      .pipe(
        switchMap(({ status, type }) => {
          this.loading.set(true);
          this.loadFailed.set(false);
          return this.internshipService.getRequests(status, type).pipe(
            catchError(() => {
              this.loadFailed.set(true);
              return EMPTY;
            }),
            finalize(() => this.loading.set(false)),
          );
        }),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((proposals) => this.proposals.set(proposals));
  }

  protected loadProposals(): void {
    this.refreshCount.update((count) => count + 1);
  }

  protected openProposal(proposal: InternshipRequest): void {
    this.reviewNote = '';
    this.selected.set(proposal);
  }

  protected closeProposal(): void {
    if (!this.submitting()) this.selected.set(null);
  }

  protected review(status: ReviewRequestPayload['status']): void {
    const proposal = this.selected();
    if (!proposal || proposal.status !== 'PENDING' || this.submitting()) return;

    this.submitting.set(true);
    this.internshipService
      .reviewRequest(proposal.id, { status, review_note: this.reviewNote.trim() || null })
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => this.submitting.set(false)),
      )
      .subscribe({
        next: (updated) => {
          this.proposals.update((proposals) =>
            proposals.map((item) => (item.id === updated.id ? updated : item)),
          );
          this.selected.set(null);
          this.message.success(status === 'APPROVED' ? 'Đã duyệt đề xuất.' : 'Đã từ chối đề xuất.');
        },
        error: (error) => {
          if (error.status === 400 || error.status === 404) {
            this.selected.set(null);
            this.loadProposals();
            this.message.warning('Không thể xử lý đề xuất này. Danh sách đang được tải lại.');
            return;
          }
          this.message.error('Không thể lưu kết quả duyệt. Vui lòng thử lại.');
        },
      });
  }
}
