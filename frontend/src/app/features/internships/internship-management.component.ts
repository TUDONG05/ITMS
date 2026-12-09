import { CommonModule } from '@angular/common';
import {
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { FormBuilder, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { NzBadgeModule } from 'ng-zorro-antd/badge';
import { NzButtonModule } from 'ng-zorro-antd/button';
import { NzCardModule } from 'ng-zorro-antd/card';
import { NzDatePickerModule } from 'ng-zorro-antd/date-picker';
import { NzDividerModule } from 'ng-zorro-antd/divider';
import { NzFormModule } from 'ng-zorro-antd/form';
import { NzIconModule } from 'ng-zorro-antd/icon';
import { NzInputModule } from 'ng-zorro-antd/input';
import { NzMessageService } from 'ng-zorro-antd/message';
import { NzModalModule } from 'ng-zorro-antd/modal';
import { NzPopconfirmModule } from 'ng-zorro-antd/popconfirm';
import { NzSelectModule } from 'ng-zorro-antd/select';
import { NzSpinModule } from 'ng-zorro-antd/spin';
import { NzTableModule } from 'ng-zorro-antd/table';
import { NzTagModule } from 'ng-zorro-antd/tag';

import {
  CreateInternshipPayload,
  Internship,
  InternshipMember,
  InternshipRoadmap,
  InternshipService,
  InternshipStatus,
  MemberStatus,
  internshipPositionLabel,
  UpdateInternshipPayload,
  UpdateMemberPayload,
  UserSummary,
} from '../../core/api/internship.service';
import { Roadmap, TrainingService } from '../../core/api/training.service';
import { ExcelExportButtonComponent } from '../../core/export/excel-export-button.component';
import { ExcelColumn, excelDate } from '../../core/export/excel-export';

@Component({
  selector: 'app-internship-management',
  standalone: true,
  imports: [
    ExcelExportButtonComponent,
    CommonModule,
    FormsModule,
    ReactiveFormsModule,
    NzBadgeModule,
    NzButtonModule,
    NzCardModule,
    NzDatePickerModule,
    NzDividerModule,
    NzFormModule,
    NzIconModule,
    NzInputModule,
    NzModalModule,
    NzPopconfirmModule,
    NzSelectModule,
    NzSpinModule,
    NzTableModule,
    NzTagModule,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="internship-page feature-page-layout">
      <!-- Header Actions -->
      <div class="page-header feature-page-header">
        <div class="header-titles">
          <h1 class="feature-page-title">Quản lý Đợt thực tập</h1>
        </div>
        <button nz-button nzType="primary" (click)="openCreateModal()" class="btn-create-batch">
          <span nz-icon nzType="plus"></span>
          Tạo đợt thực tập
        </button>
      </div>

      <!-- Main Content Cards -->
      <nz-card [nzBordered]="false" class="main-card">
        <!-- Toolbar: Tìm kiếm và Lọc trạng thái -->
        <div class="table-toolbar">
          <div class="search-box">
            <input
              type="text"
              nz-input
              placeholder="Tìm kiếm tên đợt thực tập..."
              [ngModel]="searchQuery()"
              (ngModelChange)="onSearchChange($event)"
            />
          </div>

          <div class="filter-box">
            <span class="filter-label">Trạng thái:</span>
            <nz-select
              [ngModel]="statusFilter()"
              (ngModelChange)="onStatusChange($event)"
              nzPlaceHolder="Trạng thái"
              class="status-filter-select"
            >
              <nz-option nzValue="" nzLabel="Tất cả trạng thái"></nz-option>
              <nz-option nzValue="DRAFT" nzLabel="Bản nháp"></nz-option>
              <nz-option nzValue="OPEN" nzLabel="Đang mở"></nz-option>
              <nz-option nzValue="ONGOING" nzLabel="Đang diễn ra"></nz-option>
              <nz-option nzValue="COMPLETED" nzLabel="Đã kết thúc"></nz-option>
              <nz-option nzValue="CANCELLED" nzLabel="Đã hủy"></nz-option>
            </nz-select>
          </div>
        </div>

        <!-- Internships Table -->
        <app-excel-export-button
          fileName="dot-thuc-tap"
          sheetName="Đợt thực tập"
          [columns]="internshipExcelColumns"
          [rows]="filteredInternships()"
        />
        <nz-table
          #internshipTable
          [nzData]="filteredInternships()"
          [nzLoading]="isLoading()"
          [nzShowPagination]="true"
          [nzPageSize]="10"
          class="responsive-table internship-table"
        >
          <thead>
            <tr>
              <th>Tên đợt thực tập</th>
              <th>Thời gian bắt đầu</th>
              <th>Thời gian kết thúc</th>
              <th>Trạng thái</th>
              <th nzAlign="center">Số lượng thực tập sinh</th>
              <th nzAlign="center">Thao tác</th>
            </tr>
          </thead>
          <tbody>
            @for (item of internshipTable.data; track item.id) {
              <tr [class.selected-row]="selectedInternship()?.id === item.id">
                <td data-label="Tên đợt">
                  <span class="cell-value item-name"
                    ><strong>{{ item.name }}</strong></span
                  >
                </td>
                <td data-label="Bắt đầu">
                  <span class="cell-value">{{ item.start_date }}</span>
                </td>
                <td data-label="Kết thúc">
                  <span class="cell-value">{{ item.end_date }}</span>
                </td>
                <td data-label="Trạng thái">
                  <div class="cell-value">
                    <nz-tag [nzColor]="getStatusColor(item.status)">
                      {{ getStatusLabel(item.status) }}
                    </nz-tag>
                  </div>
                </td>
                <td data-label="Số lượng Intern" nzAlign="center">
                  <div class="cell-value member-count">
                    <span class="count-number">{{ item.members_count ?? 0 }}</span>
                    <span class="count-label">thực tập sinh</span>
                  </div>
                </td>
                <td data-label="" class="actions-cell" nzAlign="center">
                  <div class="table-actions">
                    <button
                      nz-button
                      nzType="default"
                      nzSize="small"
                      (click)="selectInternship(item)"
                      [class.btn-active]="selectedInternship()?.id === item.id"
                      class="btn-manage-intern"
                    >
                      <span nz-icon nzType="team"></span>
                      Quản lý thực tập
                    </button>
                    <button
                      nz-button
                      nzType="text"
                      nzSize="small"
                      (click)="openEditModal(item)"
                      class="btn-edit-batch"
                    >
                      <span nz-icon nzType="edit"></span>
                      Chỉnh sửa
                    </button>
                    <button
                      nz-button
                      nzType="text"
                      nzDanger
                      nzSize="small"
                      type="button"
                      nz-popconfirm
                      [nzPopconfirmTitle]="'Xóa đợt thực tập “' + item.name + '”?'"
                      nzOkText="Xóa"
                      nzCancelText="Hủy"
                      (nzOnConfirm)="deleteInternship(item)"
                      [disabled]="deletingInternshipId() !== null"
                      [nzLoading]="deletingInternshipId() === item.id"
                    >
                      <span nz-icon nzType="delete"></span>Xóa
                    </button>
                  </div>
                </td>
              </tr>
            }
          </tbody>
        </nz-table>
      </nz-card>

      <!-- Member Management Panel (When an internship is selected) -->
      @if (selectedInternship(); as current) {
        <nz-card [nzBordered]="false" class="member-card" [nzTitle]="memberCardTitle">
          <ng-template #memberCardTitle>
            <div class="member-panel-header">
              <span nz-icon nzType="team" class="panel-icon"></span>
              <span class="member-panel-title-text"
                >Danh sách Intern trong đợt: <strong>{{ current.name }}</strong></span
              >
              <nz-tag [nzColor]="getStatusColor(current.status)" class="member-panel-tag">
                {{ getStatusLabel(current.status) }}
              </nz-tag>
            </div>
          </ng-template>

          <!-- Member Toolbar with Search Intern -->
          <div class="table-toolbar member-toolbar">
            <div class="search-box">
              <input
                type="text"
                nz-input
                placeholder="🔎 Tìm kiếm tên thực tập sinh..."
                [ngModel]="memberSearchQuery()"
                (ngModelChange)="onMemberSearchChange($event)"
              />
            </div>
          </div>

          <!-- Members Table -->
          <app-excel-export-button
            fileName="thanh-vien-thuc-tap"
            sheetName="Thành viên thực tập"
            [columns]="memberExcelColumns"
            [rows]="filteredMembers()"
          />
          <nz-table
            #memberTable
            [nzData]="filteredMembers()"
            [nzLoading]="isMembersLoading()"
            [nzShowPagination]="true"
            [nzPageSize]="10"
            [nzScroll]="{ x: '1200px' }"
            class="responsive-table member-table"
          >
            <thead>
              <tr>
                <th>Thực tập sinh (Intern)</th>
                <th>Email</th>
                <th>Vị trí thực tập</th>
                <th>Lộ trình đào tạo</th>
                <th>Mentor phụ trách</th>
                <th>Thời gian thực tập</th>
                <th>Trạng thái</th>
                <th nzAlign="center">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              @for (member of memberTable.data; track member.id) {
                <tr>
                  <td data-label="Thực tập sinh">
                    <span class="cell-value item-name"
                      ><strong>{{ member.intern?.full_name || 'Intern' }}</strong></span
                    >
                  </td>
                  <td data-label="Email">
                    <span class="cell-value email-cell">{{ member.intern?.email || '—' }}</span>
                  </td>
                  <td data-label="Vị trí thực tập">
                    <span class="cell-value">{{ positionLabel(member.position) }}</span>
                  </td>
                  <td data-label="Lộ trình">
                    @if (member.roadmap_id) {
                      <nz-tag nzColor="blue">{{ roadmapName(member.roadmap_id) }}</nz-tag>
                    } @else {
                      <span class="unassigned-text">Chưa giao</span>
                    }
                  </td>
                  <td data-label="Mentor">
                    <div class="cell-value">
                      @if (member.mentor) {
                        <div class="mentor-badge">
                          <span nz-icon nzType="solution"></span>
                          <span>{{ member.mentor.full_name }}</span>
                        </div>
                      } @else {
                        <span class="unassigned-text">Chưa phân công</span>
                      }
                    </div>
                  </td>
                  <td data-label="Thời gian">
                    <div class="cell-value date-range">
                      <span>{{ member.start_date || current.start_date }}</span>
                      <span nz-icon nzType="arrow-right" class="date-arrow"></span>
                      <span>{{ member.end_date || current.end_date }}</span>
                    </div>
                  </td>
                  <td data-label="Trạng thái">
                    <div class="cell-value">
                      <nz-tag [nzColor]="getMemberStatusColor(member.status)">
                        {{ getMemberStatusLabel(member.status) }}
                      </nz-tag>
                    </div>
                  </td>
                  <td data-label="" class="actions-cell" nzAlign="center">
                    <button
                      nz-button
                      nzType="text"
                      nzSize="small"
                      (click)="openEditMemberModal(member)"
                      class="btn-edit-member"
                    >
                      <span nz-icon nzType="edit"></span>
                      Chỉnh sửa
                    </button>
                  </td>
                </tr>
              }
              @if (filteredMembers().length === 0 && !isMembersLoading()) {
                <tr class="empty-row">
                  <td colspan="8" class="empty-members">
                    <p>
                      {{
                        memberSearchQuery()
                          ? 'Không tìm thấy thực tập sinh phù hợp.'
                          : 'Đợt thực tập này chưa có Intern nào tham gia.'
                      }}
                    </p>
                    @if (!memberSearchQuery()) {
                      <p class="text-slate-400 text-xs mt-2">
                        Thực tập sinh sẽ xuất hiện tại đây sau khi đơn đăng ký được phê duyệt tại
                        Quản lý yêu cầu.
                      </p>
                    }
                  </td>
                </tr>
              }
            </tbody>
          </nz-table>
        </nz-card>
      }

      <!-- Modal: Tạo / Chỉnh sửa Đợt thực tập -->
      <nz-modal
        [(nzVisible)]="isInternshipModalVisible"
        [nzTitle]="editingInternship() ? 'Chỉnh sửa Đợt thực tập' : 'Tạo Đợt thực tập mới'"
        (nzOnCancel)="closeInternshipModal()"
        (nzOnOk)="saveInternship()"
        [nzOkLoading]="isSavingInternship()"
        nzWidth="540px"
      >
        <ng-container *nzModalContent>
          <form [formGroup]="internshipForm" nz-form nzLayout="vertical">
            <nz-form-item>
              <nz-form-label nzRequired>Tên đợt thực tập</nz-form-label>
              <nz-form-control nzErrorTip="Vui lòng nhập tên đợt thực tập (tối thiểu 3 ký tự)">
                <input nz-input formControlName="name" placeholder="Ví dụ: Đợt thực tập Thu 2026" />
              </nz-form-control>
            </nz-form-item>

            <div class="form-row">
              <nz-form-item class="form-col">
                <nz-form-label nzRequired>Ngày bắt đầu</nz-form-label>
                <nz-form-control nzErrorTip="Chọn ngày bắt đầu">
                  <input nz-input type="date" formControlName="start_date" />
                </nz-form-control>
              </nz-form-item>

              <nz-form-item class="form-col">
                <nz-form-label nzRequired>Ngày kết thúc</nz-form-label>
                <nz-form-control nzErrorTip="Chọn ngày kết thúc">
                  <input nz-input type="date" formControlName="end_date" />
                </nz-form-control>
              </nz-form-item>
            </div>

            <nz-form-item>
              <nz-form-label nzRequired>Trạng thái</nz-form-label>
              <nz-form-control>
                <nz-select formControlName="status">
                  <nz-option nzValue="DRAFT" nzLabel="Bản nháp (DRAFT)"></nz-option>
                  <nz-option nzValue="OPEN" nzLabel="Đang mở (OPEN)"></nz-option>
                  <nz-option nzValue="ONGOING" nzLabel="Đang diễn ra (ONGOING)"></nz-option>
                  <nz-option nzValue="COMPLETED" nzLabel="Đã kết thúc"></nz-option>
                  <nz-option nzValue="CANCELLED" nzLabel="Đã hủy (CANCELLED)"></nz-option>
                </nz-select>
              </nz-form-control>
            </nz-form-item>

            <nz-form-item>
              <nz-form-label>Lộ trình theo vị trí thực tập</nz-form-label>
              <nz-form-control
                nzErrorTip="Mỗi vị trí chỉ được chọn một lộ trình đã phân loại và đang hoạt động."
              >
                <nz-select
                  formControlName="roadmap_ids"
                  nzMode="multiple"
                  nzPlaceHolder="Chọn lộ trình cho từng vị trí"
                  nzAllowClear
                  nzShowSearch
                >
                  @for (roadmap of roadmapOptions(); track roadmap.id) {
                    <nz-option
                      [nzValue]="roadmap.id"
                      [nzLabel]="
                        positionLabel(roadmap.position) +
                        ' — ' +
                        roadmap.name +
                        (roadmap.status !== 'ACTIVE' ? ' (' + roadmap.status + ')' : '')
                      "
                      [nzDisabled]="
                        !roadmap.position ||
                        (roadmap.status !== 'ACTIVE' && !isOriginallyConfigured(roadmap.id))
                      "
                    ></nz-option>
                  }
                </nz-select>
                <p class="form-hint">Mỗi vị trí thực tập chỉ chọn một lộ trình.</p>
              </nz-form-control>
            </nz-form-item>

            <nz-form-item>
              <nz-form-label>Mô tả chi tiết</nz-form-label>
              <nz-form-control>
                <textarea
                  nz-input
                  rows="3"
                  formControlName="description"
                  placeholder="Mô tả mục tiêu, yêu cầu hoặc lộ trình đào tạo của đợt..."
                ></textarea>
              </nz-form-control>
            </nz-form-item>
          </form>
        </ng-container>
      </nz-modal>

      <!-- Modal: Chỉnh sửa thông tin thực tập sinh -->
      <nz-modal
        [(nzVisible)]="isEditMemberModalVisible"
        nzTitle="Chỉnh sửa thông tin thực tập sinh"
        (nzOnCancel)="closeEditMemberModal()"
        (nzOnOk)="saveEditMember()"
        [nzOkLoading]="isSavingEditMember()"
        nzOkText="Lưu thay đổi"
        nzCancelText="Hủy"
        nzWidth="540px"
      >
        <ng-container *nzModalContent>
          <form [formGroup]="editMemberForm" nz-form nzLayout="vertical">
            <div class="form-row">
              <nz-form-item class="form-col">
                <nz-form-label>Tên thực tập sinh</nz-form-label>
                <nz-form-control>
                  <input nz-input formControlName="intern_name" />
                </nz-form-control>
              </nz-form-item>

              <nz-form-item class="form-col">
                <nz-form-label>Email</nz-form-label>
                <nz-form-control>
                  <input nz-input formControlName="intern_email" />
                </nz-form-control>
              </nz-form-item>
            </div>

            <nz-form-item>
              <nz-form-label nzRequired>Trạng thái thực tập sinh</nz-form-label>
              <nz-form-control nzErrorTip="Vui lòng chọn trạng thái">
                <nz-select formControlName="status">
                  <nz-option nzValue="ACTIVE" nzLabel="Đang thực tập"></nz-option>
                  <nz-option nzValue="EXTENDED" nzLabel="Gia hạn"></nz-option>
                  <nz-option nzValue="STOPPED" nzLabel="Tạm dừng"></nz-option>
                  <nz-option nzValue="COMPLETED" nzLabel="Đã kết thúc"></nz-option>
                </nz-select>
              </nz-form-control>
            </nz-form-item>

            <nz-form-item>
              <nz-form-label>Vị trí thực tập</nz-form-label>
              <p>{{ positionLabel(selectedMemberForEdit()?.position) }}</p>
            </nz-form-item>
            <nz-form-item>
              <nz-form-label>Mentor phụ trách</nz-form-label>
              <nz-form-control>
                <nz-select
                  formControlName="mentor_id"
                  nzPlaceHolder="Chưa phân công (chọn Mentor)"
                  nzAllowClear
                  nzShowSearch
                >
                  @for (mentor of availableMentors(); track mentor.id) {
                    <nz-option
                      [nzValue]="mentor.id"
                      [nzLabel]="mentor.full_name + ' (' + mentor.email + ')'"
                    ></nz-option>
                  }
                </nz-select>
              </nz-form-control>
            </nz-form-item>

            <div class="form-row">
              <nz-form-item class="form-col">
                <nz-form-label nzRequired>Ngày bắt đầu</nz-form-label>
                <nz-form-control nzErrorTip="Chọn ngày bắt đầu">
                  <input nz-input type="date" formControlName="start_date" />
                </nz-form-control>
              </nz-form-item>

              <nz-form-item class="form-col">
                <nz-form-label nzRequired>Ngày kết thúc</nz-form-label>
                <nz-form-control nzErrorTip="Chọn ngày kết thúc">
                  <input nz-input type="date" formControlName="end_date" />
                </nz-form-control>
              </nz-form-item>
            </div>
          </form>
        </ng-container>
      </nz-modal>
    </div>
  `,
  styles: [
    `
      :host {
        display: block;
        width: 100%;
        max-width: 100%;
        min-width: 0;
        box-sizing: border-box;
      }

      .internship-page {
        display: flex;
        flex-direction: column;
        gap: 20px;
        width: 100%;
        max-width: 100%;
        min-width: 0;
        box-sizing: border-box;
      }

      .page-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #fff;
        padding: 18px 24px;
        border-radius: 8px;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
        width: 100%;
        box-sizing: border-box;

        .header-titles {
          h2 {
            margin: 0 0 4px;
            font-size: 20px;
            font-weight: 600;
            color: #1a1a1a;
          }
        }
      }

      .main-card,
      .member-card {
        width: 100%;
        max-width: 100%;
        min-width: 0;
        box-sizing: border-box;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
      }

      .table-toolbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 16px;
        margin-bottom: 16px;
        flex-wrap: wrap;
        width: 100%;
        box-sizing: border-box;

        .search-box {
          flex: 1;
          min-width: 260px;
          max-width: 380px;
        }

        .filter-box {
          display: flex;
          align-items: center;
          gap: 8px;

          .filter-label {
            font-size: 14px;
            color: #555;
            white-space: nowrap;
          }

          .status-filter-select {
            width: 180px;
          }
        }
      }

      .member-toolbar {
        margin-top: 4px;
        margin-bottom: 16px;
      }

      .selected-row {
        background-color: #f0f7ff !important;
      }

      .date-arrow {
        margin: 0 6px;
        font-size: 11px;
        color: #999;
      }

      .desc-text {
        color: #555;
        font-size: 13px;
        max-width: 250px;
        display: inline-block;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .table-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        justify-content: center;

        .btn-active {
          border-color: #1890ff;
          color: #1890ff;
          font-weight: 600;
        }
      }

      @media (768px < width <= 1024px) {
        .internship-table th,
        .internship-table td {
          padding-inline: 8px;
          overflow-wrap: anywhere;
        }
      }

      .member-panel-header {
        display: flex;
        align-items: center;
        font-size: 16px;

        .panel-icon {
          margin-right: 8px;
          color: #1890ff;
        }
      }

      .member-count {
        display: inline-flex;
        align-items: baseline;
        gap: 4px;
      }

      .count-number {
        font-size: 15px;
        font-weight: 600;
        color: #1890ff;
      }

      .count-label {
        font-size: 13px;
        color: #666;
      }

      .mentor-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: #2f54eb;
        font-weight: 500;
      }

      .unassigned-text {
        color: #fa8c16;
        font-style: italic;
        font-size: 12px;
      }

      .empty-members {
        text-align: center;
        padding: 30px;
        color: #888;

        p {
          margin-bottom: 12px;
        }
      }

      .form-row {
        display: flex;
        gap: 16px;

        .form-col {
          flex: 1;
        }
      }

      .assign-info-box {
        background: #fafafa;
        padding: 12px 16px;
        border-radius: 6px;
        margin-bottom: 16px;
        border-left: 3px solid #1890ff;

        p {
          margin: 4px 0;
          font-size: 13px;
        }
      }

      .cell-value {
        display: inline;
      }

      .cell-value.date-range {
        display: inline-flex;
        align-items: center;
        gap: 2px;
      }

      .cell-value.member-count {
        display: inline-flex;
        align-items: baseline;
        gap: 4px;
      }

      .item-name {
        color: #0f172a;
      }

      /* ==========================================================================
         RESPONSIVE BREAKPOINTS: Mobile & Tablet Optimization
         Covers: 320px, 375px, 390px, 393px, 430px, and tablet <= 768px
         ========================================================================== */
      @media (max-width: 768px) {
        :host {
          overflow-x: hidden;
        }

        .internship-page {
          gap: 14px;
          width: 100% !important;
          max-width: 100% !important;
          min-width: 0 !important;
          box-sizing: border-box !important;
        }

        .page-header {
          flex-direction: column !important;
          align-items: stretch !important;
          gap: 12px !important;
          padding: 14px 16px !important;
          width: 100% !important;
          max-width: 100% !important;
          box-sizing: border-box !important;

          .header-titles {
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;

            h2 {
              font-size: 18px !important;
              word-break: break-word !important;
              overflow-wrap: anywhere !important;
            }
          }

          .btn-create-batch {
            width: 100% !important;
            min-height: 40px !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            font-size: 14px !important;
            font-weight: 500 !important;
          }
        }

        :host ::ng-deep .main-card,
        :host ::ng-deep .member-card {
          width: 100% !important;
          max-width: 100% !important;
          min-width: 0 !important;
          box-sizing: border-box !important;

          .ant-card-body {
            padding: 12px !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
          }
        }

        :host ::ng-deep .member-card {
          .ant-card-head {
            padding: 12px 14px !important;
            min-height: auto !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
          }

          .ant-card-head-wrapper {
            display: flex !important;
            flex-direction: column !important;
            align-items: stretch !important;
            gap: 10px !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
          }

          .ant-card-head-title {
            display: block !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            padding: 0 !important;
            white-space: normal !important;
            word-break: break-word !important;
            overflow-wrap: anywhere !important;
            overflow: visible !important;
            text-overflow: clip !important;
          }

          .ant-card-extra {
            margin-left: 0 !important;
            float: none !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            padding: 0 !important;
            box-sizing: border-box !important;

            .btn-add-member-top {
              width: 100% !important;
              min-height: 38px !important;
              display: inline-flex !important;
              align-items: center !important;
              justify-content: center !important;
              font-size: 13px !important;
            }
          }
        }

        .member-panel-header {
          display: flex !important;
          flex-wrap: wrap !important;
          align-items: center !important;
          gap: 6px !important;
          width: 100% !important;
          max-width: 100% !important;
          min-width: 0 !important;
          box-sizing: border-box !important;
          font-size: 15px !important;
          line-height: 1.4 !important;

          .panel-icon {
            margin-right: 4px !important;
            flex-shrink: 0 !important;
          }

          .member-panel-title-text {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            word-break: break-word !important;
            overflow-wrap: anywhere !important;
          }

          .member-panel-tag {
            flex-shrink: 0 !important;
            margin: 0 !important;
          }
        }

        .table-toolbar {
          flex-direction: column !important;
          align-items: stretch !important;
          gap: 10px !important;
          margin-bottom: 12px !important;
          width: 100% !important;
          max-width: 100% !important;

          .search-box {
            min-width: 0 !important;
            max-width: 100% !important;
            width: 100% !important;
            box-sizing: border-box !important;

            input {
              width: 100% !important;
              max-width: 100% !important;
              min-height: 38px !important;
              font-size: 13px !important;
              box-sizing: border-box !important;
            }
          }

          .filter-box {
            width: 100% !important;
            max-width: 100% !important;
            justify-content: space-between !important;
            box-sizing: border-box !important;

            .filter-label {
              font-size: 13px !important;
              flex-shrink: 0 !important;
            }

            .status-filter-select {
              flex: 1 1 auto !important;
              width: auto !important;
              min-width: 0 !important;
              max-width: calc(100% - 85px) !important;
            }
          }
        }

        .member-toolbar {
          margin-bottom: 12px !important;

          .search-box {
            min-width: 0 !important;
            max-width: 100% !important;
            width: 100% !important;
            box-sizing: border-box !important;

            input {
              width: 100% !important;
              max-width: 100% !important;
              min-height: 38px !important;
              font-size: 13px !important;
              box-sizing: border-box !important;
            }
          }
        }

        /* ---------------------------------------------------------
           Card/List Layout Transformation for Tables on Mobile
           --------------------------------------------------------- */
        :host ::ng-deep .responsive-table {
          width: 100% !important;
          max-width: 100% !important;
          box-sizing: border-box !important;

          .ant-table-wrapper,
          .ant-spin-nested-loading,
          .ant-spin-container,
          .ant-table,
          .ant-table-container,
          .ant-table-content,
          table,
          tbody {
            display: block !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
          }

          .ant-table-thead {
            display: none !important;
          }

          .ant-table-tbody
            > tr:not(.empty-row):not(.ant-table-placeholder):not(.ant-table-measure-now) {
            display: block !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
            margin-bottom: 14px !important;
            padding: 12px 14px !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 8px !important;
            background: #ffffff !important;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04) !important;
            transition:
              border-color 0.2s,
              box-shadow 0.2s;

            &.selected-row {
              border-color: #1890ff !important;
              background: #f0f7ff !important;
              box-shadow: 0 2px 8px rgba(24, 144, 255, 0.12) !important;
            }
          }

          .ant-table-tbody > tr.empty-row,
          .ant-table-placeholder {
            display: block !important;
            width: 100% !important;

            > td {
              display: block !important;
              width: 100% !important;
              border: none !important;
              padding: 24px 12px !important;
              text-align: center !important;

              &::before {
                display: none !important;
              }
            }
          }

          .ant-table-tbody
            > tr:not(.empty-row):not(.ant-table-placeholder):not(.ant-table-measure-now)
            > td {
            display: flex !important;
            justify-content: space-between !important;
            align-items: flex-start !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
            padding: 8px 0 !important;
            border: none !important;
            border-bottom: 1px dashed #f1f5f9 !important;
            font-size: 13px !important;

            &::before {
              content: attr(data-label);
              font-weight: 600;
              color: #64748b;
              font-size: 12px;
              text-transform: uppercase;
              letter-spacing: 0.03em;
              text-align: left;
              margin-right: 12px;
              padding-top: 1px;
              flex-shrink: 0;
              min-width: 80px;
              max-width: 130px;
            }

            &:not([data-label])::before,
            &[data-label='']::before {
              display: none !important;
            }

            .cell-value {
              flex: 1 1 auto;
              min-width: 0 !important;
              text-align: right;
              overflow-wrap: anywhere !important;
              word-break: break-word !important;
              color: #1e293b;

              nz-tag {
                margin: 0 !important;
              }
            }

            .cell-value.date-range {
              display: inline-flex;
              align-items: center;
              flex-wrap: wrap;
              justify-content: flex-end;
              gap: 2px;
            }

            .cell-value.member-count {
              display: inline-flex;
              align-items: baseline;
              justify-content: flex-end;
              gap: 4px;
            }

            .email-cell {
              overflow-wrap: anywhere !important;
              word-break: break-word !important;
              font-size: 13px;
              color: #334155;
            }

            .item-name {
              color: #0f172a;
              font-weight: 600;
            }

            &:last-child,
            &.actions-cell {
              border-bottom: none !important;
              padding-top: 12px !important;
              padding-bottom: 2px !important;
              display: block !important;
              width: 100% !important;

              &::before {
                display: none !important;
              }
            }
          }
        }

        .table-actions {
          display: flex !important;
          width: 100% !important;
          gap: 8px !important;
          box-sizing: border-box !important;

          .btn-manage-intern,
          .btn-edit-batch {
            flex: 1 0 auto !important;
            min-width: 0 !important;
            width: auto !important;
            min-height: 38px !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            font-size: 13px !important;
            border-radius: 6px !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
          }
        }

        .btn-edit-member {
          width: 100% !important;
          min-height: 38px !important;
          display: inline-flex !important;
          align-items: center !important;
          justify-content: center !important;
          border: 1px solid #d9d9d9 !important;
          border-radius: 6px !important;
          background: #fafafa !important;
          font-size: 13px !important;
          font-weight: 500 !important;
          color: #1890ff !important;
          box-sizing: border-box !important;

          &:hover,
          &:active {
            background: #e6f7ff !important;
            border-color: #1890ff !important;
          }
        }
      }

      /* ---------------------------------------------------------
         Mobile Modals, Dialogs, Form Fields (<= 576px)
         --------------------------------------------------------- */
      @media (max-width: 576px) {
        :host ::ng-deep .ant-modal {
          width: auto !important;
          max-width: calc(100vw - 16px) !important;
          margin: 8px auto !important;
          top: 10px !important;
          padding-bottom: 10px !important;

          .ant-modal-content {
            border-radius: 12px;
          }

          .ant-modal-header {
            padding: 14px 16px;
            border-radius: 12px 12px 0 0;
          }

          .ant-modal-title {
            font-size: 16px;
            font-weight: 600;
          }

          .ant-modal-body {
            padding: 16px 14px;
            max-height: calc(85vh - 110px);
            overflow-y: auto;
          }

          .ant-modal-footer {
            padding: 10px 14px;
            display: flex;
            gap: 8px;

            button {
              flex: 1;
              min-height: 40px;
              margin: 0 !important;
              font-size: 13px;
            }
          }
        }

        .form-row {
          flex-direction: column !important;
          gap: 0 !important;
        }

        nz-form-item {
          margin-bottom: 14px;
        }

        /* Responsive Pagination */
        :host ::ng-deep .ant-pagination {
          display: flex !important;
          justify-content: center !important;
          flex-wrap: wrap !important;
          float: none !important;
          gap: 4px;
          margin: 16px 0 6px !important;
          width: 100% !important;

          .ant-pagination-prev,
          .ant-pagination-next,
          .ant-pagination-item {
            min-width: 30px;
            height: 30px;
            line-height: 28px;
            margin-right: 2px !important;
          }
        }
      }

      /* ---------------------------------------------------------
         Extra Small Phones (<= 360px: e.g. iPhone SE 320px)
         --------------------------------------------------------- */
      @media (max-width: 360px) {
        :host ::ng-deep .main-card,
        :host ::ng-deep .member-card {
          .ant-card-body {
            padding: 10px 8px !important;
          }
        }

        :host
          ::ng-deep
          .responsive-table
          .ant-table-tbody
          > tr:not(.empty-row):not(.ant-table-placeholder):not(.ant-table-measure-now) {
          padding: 10px 10px !important;
        }

        .table-actions {
          flex-direction: column !important;
          gap: 6px !important;

          .btn-manage-intern,
          .btn-edit-batch {
            width: 100% !important;
            flex: none !important;
          }
        }

        .date-range {
          font-size: 12px;
        }
      }
    `,
  ],
})
export class InternshipManagementComponent implements OnInit {
  protected readonly internshipExcelColumns: readonly ExcelColumn<Internship>[] = [
    { header: 'Tên đợt thực tập', value: (row) => row.name },
    { header: 'Ngày bắt đầu', value: (row) => excelDate(row.start_date) },
    { header: 'Ngày kết thúc', value: (row) => excelDate(row.end_date) },
    { header: 'Trạng thái', value: (row) => this.getStatusLabel(row.status) },
    { header: 'Số thực tập sinh', value: (row) => row.members_count ?? 0 },
  ];

  protected readonly memberExcelColumns: readonly ExcelColumn<InternshipMember>[] = [
    { header: 'Thực tập sinh', value: (row) => row.intern?.full_name },
    { header: 'Email', value: (row) => row.intern?.email },
    { header: 'Vị trí thực tập', value: (row) => this.positionLabel(row.position) },
    {
      header: 'Lộ trình đào tạo',
      value: (row) => (row.roadmap_id ? this.roadmapName(row.roadmap_id) : 'Chưa giao'),
    },
    { header: 'Mentor phụ trách', value: (row) => row.mentor?.full_name ?? 'Chưa phân công' },
    {
      header: 'Ngày bắt đầu',
      value: (row) => excelDate(row.start_date || this.selectedInternship()?.start_date),
    },
    {
      header: 'Ngày kết thúc',
      value: (row) => excelDate(row.end_date || this.selectedInternship()?.end_date),
    },
    { header: 'Trạng thái', value: (row) => this.getMemberStatusLabel(row.status) },
  ];

  protected readonly positionLabel = internshipPositionLabel;
  private readonly internshipService = inject(InternshipService);
  private readonly trainingService = inject(TrainingService);
  private readonly fb = inject(FormBuilder);
  private readonly message = inject(NzMessageService);
  private readonly cdr = inject(ChangeDetectorRef);

  protected readonly internships = signal<Internship[]>([]);
  protected readonly isLoading = signal<boolean>(false);
  protected readonly selectedInternship = signal<Internship | null>(null);
  protected readonly deletingInternshipId = signal<string | null>(null);

  protected readonly searchQuery = signal<string>('');
  protected readonly statusFilter = signal<InternshipStatus | ''>('');

  protected readonly members = signal<InternshipMember[]>([]);
  protected readonly isMembersLoading = signal<boolean>(false);
  protected readonly memberSearchQuery = signal<string>('');

  protected readonly availableInterns = signal<UserSummary[]>([]);
  protected readonly availableMentors = signal<UserSummary[]>([]);
  protected readonly availableRoadmaps = signal<Roadmap[]>([]);
  protected readonly roadmapOptions = computed<InternshipRoadmap[]>(() => {
    const roadmaps: InternshipRoadmap[] = [...this.availableRoadmaps()];
    for (const roadmap of this.editingInternship()?.roadmaps ?? []) {
      if (!roadmaps.some((item) => item.id === roadmap.id)) roadmaps.push(roadmap);
    }
    return roadmaps;
  });

  private searchDebounceTimer?: ReturnType<typeof setTimeout>;

  // Computed filtered lists for instant client-side responsiveness
  protected readonly filteredInternships = computed(() => {
    const q = this.searchQuery().trim().toLowerCase();
    const status = this.statusFilter();
    let list = this.internships();
    if (status) {
      list = list.filter((i) => i.status === status);
    }
    if (q) {
      list = list.filter((i) => i.name.toLowerCase().includes(q));
    }
    return list;
  });

  protected readonly filteredMembers = computed(() => {
    const q = this.memberSearchQuery().trim().toLowerCase();
    const list = this.members();
    if (!q) return list;
    return list.filter(
      (m) =>
        m.intern?.full_name?.toLowerCase().includes(q) ||
        m.intern?.email?.toLowerCase().includes(q),
    );
  });

  // Modals state
  protected isInternshipModalVisible = false;
  protected isSavingInternship = signal<boolean>(false);
  protected readonly editingInternship = signal<Internship | null>(null);

  protected isEditMemberModalVisible = false;
  protected isSavingEditMember = signal<boolean>(false);
  protected readonly selectedMemberForEdit = signal<InternshipMember | null>(null);

  // Forms
  protected readonly internshipForm = this.fb.group({
    name: ['', [Validators.required, Validators.minLength(3)]],
    start_date: ['', [Validators.required]],
    end_date: ['', [Validators.required]],
    status: ['DRAFT' as InternshipStatus, [Validators.required]],
    roadmap_ids: [[] as string[]],
    description: [''],
  });

  protected readonly editMemberForm = this.fb.group({
    intern_name: [{ value: '', disabled: true }],
    intern_email: [{ value: '', disabled: true }],
    status: ['ACTIVE' as MemberStatus, [Validators.required]],
    mentor_id: [null as string | null],
    start_date: ['', [Validators.required]],
    end_date: ['', [Validators.required]],
  });

  ngOnInit(): void {
    this.loadInternships();
    this.loadUsers();
    this.loadRoadmaps();
  }

  loadRoadmaps(): void {
    this.trainingService.getRoadmaps().subscribe({
      next: (roadmaps) => this.availableRoadmaps.set(roadmaps),
      error: (err) => console.error('Không thể tải danh sách lộ trình:', err),
    });
  }

  loadInternships(): void {
    this.isLoading.set(true);
    this.internshipService
      .getInternships(0, 100, this.searchQuery(), this.statusFilter())
      .subscribe({
        next: (data) => {
          this.internships.set(data);
          this.isLoading.set(false);
          // If an internship was previously selected, refresh its reference
          const current = this.selectedInternship();
          if (current) {
            const updated = data.find((i) => i.id === current.id);
            if (updated) {
              this.selectedInternship.set(updated);
              this.loadMembers(updated.id);
            }
          }
        },
        error: () => {
          this.message.error('Không thể tải danh sách đợt thực tập.');
          this.isLoading.set(false);
        },
      });
  }

  deleteInternship(internship: Internship): void {
    if (this.deletingInternshipId() !== null) return;
    this.deletingInternshipId.set(internship.id);
    this.internshipService.deleteInternship(internship.id).subscribe({
      next: () => {
        this.internships.update((items) => items.filter((item) => item.id !== internship.id));
        if (this.selectedInternship()?.id === internship.id) {
          this.selectedInternship.set(null);
          this.members.set([]);
          this.memberSearchQuery.set('');
        }
        this.deletingInternshipId.set(null);
        this.message.success('Đã xóa đợt thực tập.');
        this.cdr.markForCheck();
      },
      error: (error) => {
        this.deletingInternshipId.set(null);
        const detail = error?.error?.detail ?? error?.error?.error?.message;
        this.message.error(
          typeof detail === 'string' ? detail : 'Không thể xóa đợt thực tập. Vui lòng thử lại.',
        );
        this.cdr.markForCheck();
      },
    });
  }

  onSearchChange(value: string): void {
    this.searchQuery.set(value);
    if (this.searchDebounceTimer) {
      clearTimeout(this.searchDebounceTimer);
    }
    this.searchDebounceTimer = setTimeout(() => {
      this.loadInternships();
    }, 300);
  }

  onStatusChange(value: InternshipStatus | ''): void {
    this.statusFilter.set(value);
    this.loadInternships();
  }

  onMemberSearchChange(value: string): void {
    this.memberSearchQuery.set(value);
  }

  loadUsers(): void {
    this.internshipService.getUsers('INTERN').subscribe({
      next: (users) => this.availableInterns.set(users),
      error: (err) => console.error('Không thể tải danh sách Intern:', err),
    });

    this.internshipService.getUsers('MENTOR').subscribe({
      next: (users) => this.availableMentors.set(users),
      error: (err) => console.error('Không thể tải danh sách Mentor:', err),
    });
  }

  selectInternship(internship: Internship): void {
    this.selectedInternship.set(internship);
    this.memberSearchQuery.set('');
    this.loadMembers(internship.id);
  }

  loadMembers(internshipId: string): void {
    this.isMembersLoading.set(true);
    this.internshipService.getMembers(internshipId).subscribe({
      next: (members) => {
        this.members.set(members);
        this.isMembersLoading.set(false);
      },
      error: () => {
        this.message.error('Không thể tải danh sách thành viên thực tập.');
        this.isMembersLoading.set(false);
      },
    });
  }

  // --- Modal Đợt thực tập ---
  openCreateModal(): void {
    this.editingInternship.set(null);
    this.internshipForm.reset({
      name: '',
      start_date: new Date().toISOString().substring(0, 10),
      end_date: new Date(Date.now() + 90 * 24 * 60 * 60 * 1000).toISOString().substring(0, 10),
      status: 'DRAFT',
      roadmap_ids: [],
      description: '',
    });
    this.isInternshipModalVisible = true;
  }

  openEditModal(item: Internship): void {
    this.editingInternship.set(item);
    this.internshipForm.patchValue({
      name: item.name,
      start_date: item.start_date,
      end_date: item.end_date,
      status: item.status,
      roadmap_ids: [...(item.roadmap_ids ?? item.roadmaps?.map((roadmap) => roadmap.id) ?? [])],
      description: item.description || '',
    });
    this.isInternshipModalVisible = true;
  }

  closeInternshipModal(): void {
    this.isInternshipModalVisible = false;
  }

  saveInternship(): void {
    if (this.internshipForm.invalid) {
      this.internshipForm.markAllAsTouched();
      return;
    }

    const formVal = this.internshipForm.getRawValue();
    if (!this.validateRoadmapSelection(formVal.roadmap_ids ?? [])) return;
    if (formVal.end_date && formVal.start_date && formVal.end_date < formVal.start_date) {
      this.message.error('Ngày kết thúc không được nhỏ hơn ngày bắt đầu.');
      return;
    }

    this.isSavingInternship.set(true);
    const editing = this.editingInternship();

    if (editing) {
      const payload: UpdateInternshipPayload = {
        name: formVal.name ?? undefined,
        start_date: formVal.start_date ?? undefined,
        end_date: formVal.end_date ?? undefined,
        status: formVal.status !== editing.status ? (formVal.status ?? undefined) : undefined,
        roadmap_ids: [...new Set(formVal.roadmap_ids ?? [])],
        description: formVal.description,
      };
      this.internshipService.updateInternship(editing.id, payload).subscribe({
        next: () => {
          this.message.success('Cập nhật đợt thực tập thành công!');
          this.isSavingInternship.set(false);
          this.closeInternshipModal();
          this.loadInternships();
        },
        error: (err) => {
          this.message.error(err?.error?.detail || 'Lỗi khi cập nhật đợt thực tập.');
          this.isSavingInternship.set(false);
        },
      });
    } else {
      const payload: CreateInternshipPayload = {
        name: formVal.name!,
        start_date: formVal.start_date!,
        end_date: formVal.end_date!,
        status: formVal.status ?? 'DRAFT',
        roadmap_ids: [...new Set(formVal.roadmap_ids ?? [])],
        description: formVal.description,
      };
      this.internshipService.createInternship(payload).subscribe({
        next: (created) => {
          this.message.success('Tạo đợt thực tập thành công!');
          this.isSavingInternship.set(false);
          this.closeInternshipModal();
          this.loadInternships();
          this.selectInternship(created);
        },
        error: (err) => {
          this.message.error(err?.error?.detail || 'Lỗi khi tạo đợt thực tập.');
          this.isSavingInternship.set(false);
        },
      });
    }
  }

  // --- Modal Chỉnh sửa Thực tập sinh ---
  openEditMemberModal(member: InternshipMember): void {
    const current = this.selectedInternship();
    this.selectedMemberForEdit.set(member);

    if (this.availableMentors().length === 0) {
      this.loadUsers();
    }

    if (member.mentor) {
      const exists = this.availableMentors().some((m) => m.id === member.mentor!.id);
      if (!exists) {
        this.availableMentors.update((list) => [...list, member.mentor!]);
      }
    }

    const effectiveStart = member.start_date || current?.start_date || '';
    const effectiveEnd = member.end_date || current?.end_date || '';
    const effectiveMentorId = member.mentor_id || member.mentor?.id || null;

    this.editMemberForm.patchValue({
      intern_name: member.intern?.full_name || 'Thực tập sinh',
      intern_email: member.intern?.email || '—',
      status: member.status || 'ACTIVE',
      mentor_id: effectiveMentorId,
      start_date: effectiveStart,
      end_date: effectiveEnd,
    });
    this.isEditMemberModalVisible = true;
    this.cdr.markForCheck();
  }

  closeEditMemberModal(): void {
    this.isEditMemberModalVisible = false;
    this.selectedMemberForEdit.set(null);
    this.cdr.markForCheck();
  }

  saveEditMember(): void {
    const member = this.selectedMemberForEdit();
    const current = this.selectedInternship();
    if (!member || !current) return;

    if (this.editMemberForm.invalid) {
      this.editMemberForm.markAllAsTouched();
      return;
    }

    const formVal = this.editMemberForm.getRawValue();
    if (formVal.start_date && formVal.end_date && formVal.end_date < formVal.start_date) {
      this.message.error('Ngày kết thúc không được nhỏ hơn ngày bắt đầu.');
      return;
    }

    const payload: UpdateMemberPayload = {
      status: formVal.status !== member.status ? (formVal.status ?? undefined) : undefined,
      start_date: formVal.start_date || undefined,
      end_date: formVal.end_date || undefined,
      mentor_id: formVal.mentor_id || null,
    };

    this.isSavingEditMember.set(true);

    this.internshipService.updateMember(member.id, payload).subscribe({
      next: () => {
        this.message.success('Cập nhật thông tin thực tập sinh thành công!');
        this.isSavingEditMember.set(false);
        this.closeEditMemberModal();
        this.loadMembers(current.id);
        this.loadInternships();
        this.cdr.markForCheck();
      },
      error: (err) => {
        this.message.error(err?.error?.detail || 'Lỗi khi cập nhật thực tập sinh.');
        this.isSavingEditMember.set(false);
        this.cdr.markForCheck();
      },
    });
  }

  // --- Helpers ---
  protected configuredRoadmaps(internship: Internship): InternshipRoadmap[] {
    if (internship.roadmaps) return internship.roadmaps;
    const ids = new Set(internship.roadmap_ids ?? []);
    return this.availableRoadmaps().filter((roadmap) => ids.has(roadmap.id));
  }

  protected isOriginallyConfigured(id: string): boolean {
    const editing = this.editingInternship();
    return (editing?.roadmap_ids ?? editing?.roadmaps?.map((roadmap) => roadmap.id) ?? []).includes(
      id,
    );
  }

  private validateRoadmapSelection(ids: string[]): boolean {
    const positions = new Set<string>();
    for (const id of new Set(ids)) {
      const roadmap = this.roadmapOptions().find((item) => item.id === id);
      if (!roadmap?.position || (roadmap.status !== 'ACTIVE' && !this.isOriginallyConfigured(id))) {
        this.internshipForm.controls.roadmap_ids.setErrors({ invalidRoadmap: true });
        this.internshipForm.controls.roadmap_ids.markAsTouched();
        this.message.error(
          'Chỉ chọn lộ trình đang hoạt động và đã được phân loại vị trí thực tập.',
        );
        return false;
      }
      if (positions.has(roadmap.position)) {
        this.internshipForm.controls.roadmap_ids.setErrors({ duplicatePosition: true });
        this.internshipForm.controls.roadmap_ids.markAsTouched();
        this.message.error('Mỗi vị trí thực tập chỉ được chọn một lộ trình.');
        return false;
      }
      positions.add(roadmap.position);
    }
    return true;
  }

  roadmapName(roadmapId: string | null): string {
    if (!roadmapId) return 'Chưa giao';
    return this.availableRoadmaps().find((roadmap) => roadmap.id === roadmapId)?.name ?? roadmapId;
  }

  getStatusColor(status: InternshipStatus): string {
    switch (status) {
      case 'DRAFT':
        return 'default';
      case 'OPEN':
        return 'processing';
      case 'ONGOING':
        return 'success';
      case 'COMPLETED':
        return 'purple';
      case 'CANCELLED':
        return 'error';
      default:
        return 'default';
    }
  }

  getStatusLabel(status: InternshipStatus): string {
    switch (status) {
      case 'DRAFT':
        return 'Bản nháp';
      case 'OPEN':
        return 'Đang mở';
      case 'ONGOING':
        return 'Đang diễn ra';
      case 'COMPLETED':
        return 'Đã kết thúc';
      case 'CANCELLED':
        return 'Đã hủy';
      default:
        return status;
    }
  }

  getMemberStatusColor(status: MemberStatus): string {
    switch (status) {
      case 'ACTIVE':
        return 'success';
      case 'EXTENDED':
        return 'warning';
      case 'STOPPED':
        return 'error';
      case 'COMPLETED':
        return 'blue';
      default:
        return 'default';
    }
  }

  getMemberStatusLabel(status: MemberStatus): string {
    switch (status) {
      case 'ACTIVE':
        return 'Đang thực tập';
      case 'EXTENDED':
        return 'Gia hạn';
      case 'STOPPED':
        return 'Tạm dừng';
      case 'COMPLETED':
        return 'Đã kết thúc';
      default:
        return status;
    }
  }
}
