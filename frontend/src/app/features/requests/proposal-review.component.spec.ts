import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import {
  CloseOutline,
  DoubleLeftOutline,
  DoubleRightOutline,
  DownOutline,
  LeftOutline,
  RightOutline,
} from '@ant-design/icons-angular/icons';
import { provideNzIcons } from 'ng-zorro-antd/icon';
import { NzMessageService } from 'ng-zorro-antd/message';
import { Subject, of, throwError } from 'rxjs';

import { InternshipRequest, InternshipService } from '../../core/api/internship.service';
import { ProposalReviewComponent } from './proposal-review.component';

const proposal: InternshipRequest = {
  id: 'proposal-1',
  internship_member_id: 'member-1',
  requested_by: 'mentor-1',
  type: 'EXTEND',
  status: 'PENDING',
  reason: 'Cần thêm thời gian hoàn thành công việc',
  requested_end_date: '2026-12-31',
  created_at: '2026-11-30T01:00:00Z',
  intern_name: 'Nguyễn Văn An',
  mentor_name: 'Trần Thị Lan',
  internship_name: 'Thực tập cuối năm',
};

describe('ProposalReviewComponent', () => {
  let fixture: ComponentFixture<ProposalReviewComponent>;
  const getRequests = vi.fn();
  const reviewRequest = vi.fn();
  const message = { success: vi.fn(), error: vi.fn(), warning: vi.fn() };

  beforeEach(() => {
    getRequests.mockReset().mockReturnValue(of([proposal]));
    reviewRequest.mockReset();
    vi.clearAllMocks();
    TestBed.configureTestingModule({
      imports: [ProposalReviewComponent],
      providers: [
        provideNoopAnimations(),
        provideNzIcons([
          CloseOutline,
          DoubleLeftOutline,
          DoubleRightOutline,
          DownOutline,
          LeftOutline,
          RightOutline,
        ]),
        { provide: InternshipService, useValue: { getRequests, reviewRequest } },
        { provide: NzMessageService, useValue: message },
      ],
    });
    fixture = TestBed.createComponent(ProposalReviewComponent);
  });

  async function render(): Promise<void> {
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  }

  function button(label: string, root: ParentNode): HTMLButtonElement {
    const match = Array.from(root.querySelectorAll('button')).find(
      (item) => item.textContent.trim() === label,
    );
    if (!match) throw new Error(`Missing button: ${label}`);
    return match;
  }

  it('shows a Mentor proposal and approves it only once while the review is pending', async () => {
    const result = new Subject<InternshipRequest>();
    reviewRequest.mockReturnValue(result);
    await render();
    expect(fixture.nativeElement.textContent).toContain(proposal.mentor_name);
    button('Xem và duyệt', fixture.nativeElement).click();
    await render();
    expect(document.body.querySelector('[role="dialog"]')?.textContent).toContain(proposal.reason);

    const approve = button('Phê duyệt', document.body);
    approve.click();
    approve.click();
    expect(reviewRequest).toHaveBeenCalledExactlyOnceWith(proposal.id, {
      status: 'APPROVED',
      review_note: null,
    });
    result.next({ ...proposal, status: 'APPROVED' });
    result.complete();
    await render();
    expect(fixture.nativeElement.textContent).not.toContain(proposal.intern_name);
  });

  it('sends the review note when rejecting and shows the decision in the history filter', async () => {
    const note = 'Chưa đủ căn cứ gia hạn';
    reviewRequest.mockReturnValue(of({ ...proposal, status: 'REJECTED', review_note: note }));
    await render();
    button('Xem và duyệt', fixture.nativeElement).click();
    await render();
    const input = document.body.querySelector<HTMLTextAreaElement>('textarea')!;
    input.value = `  ${note}  `;
    input.dispatchEvent(new Event('input'));
    button('Từ chối', document.body).click();
    await render();

    expect(reviewRequest).toHaveBeenCalledExactlyOnceWith(proposal.id, {
      status: 'REJECTED',
      review_note: note,
    });
    getRequests.mockReturnValue(of([{ ...proposal, status: 'REJECTED', review_note: note }]));
    fixture.componentInstance['statusFilter'].set('REJECTED');
    await render();
    expect(getRequests).toHaveBeenLastCalledWith('REJECTED', '');
    button('Xem chi tiết', fixture.nativeElement).click();
    await render();
    const dialog = document.body.querySelector('[role="dialog"]');
    expect(dialog?.textContent).toContain(note);
    expect(dialog?.textContent).not.toContain('Phê duyệt');
  });

  it('reloads proposals if another Admin has already reviewed the item', async () => {
    getRequests.mockReturnValueOnce(of([proposal])).mockReturnValueOnce(of([]));
    reviewRequest.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 400 })));
    await render();
    button('Xem và duyệt', fixture.nativeElement).click();
    await render();
    button('Phê duyệt', document.body).click();
    await render();

    expect(getRequests).toHaveBeenCalledTimes(2);
    expect(message.warning).toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).not.toContain(proposal.intern_name);
  });
});
