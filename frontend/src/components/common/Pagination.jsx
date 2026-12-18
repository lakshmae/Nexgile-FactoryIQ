import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import Button from './Button';

export default function Pagination({ page, totalPages, total, onPageChange }) {
  if (!total || total <= 0) return null;
  return (
    <div className="pagination no-print">
      <span>
        Showing page <strong>{page}</strong> of <strong>{totalPages}</strong> ({total} records)
      </span>
      <div className="actions-row">
        <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          <ChevronLeft size={14} /> Prev
        </Button>
        <Button variant="secondary" size="sm" disabled={page >= totalPages} onClick={() => onPageChange(page + 1)}>
          Next <ChevronRight size={14} />
        </Button>
      </div>
    </div>
  );
}
