/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import {
  ColumnDef,
  flexRender,
  getCoreRowModel,
  useReactTable,
  SortingState,
  getSortedRowModel,
  ColumnFiltersState,
  getFilteredRowModel,
  getPaginationRowModel,
} from "@tanstack/react-table";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface DataTableProps<TData, TValue> {
  columns: ColumnDef<TData, TValue>[];
  data: TData[];
}

export function DataTable<TData, TValue>({
  columns,
  data,
}: DataTableProps<TData, TValue>) {
  const { t } = useTranslation();
  const [sorting, setSorting] = useState<SortingState>([
    { id: "start_date", desc: true },
  ]);
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>([]);

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    onSortingChange: setSorting,
    getSortedRowModel: getSortedRowModel(),
    onColumnFiltersChange: setColumnFilters,
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    state: {
      sorting,
      columnFilters,
    },
  });

  // Reset to first page when filters or data change
  useEffect(() => {
    table.setPageIndex(0);
  }, [table, columnFilters, data.length]);

  const statusOptions = [
    { value: "all", label: t("home.status.all"), bgColor: "bg-secondary" },
    { value: "RUNNING", label: t("home.status.RUNNING"), bgColor: "bg-black", animate: "animate-pulse" },
    { value: "SUCCEEDED", label: t("home.status.SUCCEEDED"), bgColor: "bg-lime-600" },
    { value: "FAILED", label: t("home.status.FAILED"), bgColor: "bg-red-600" },
    { value: "TIMED_OUT", label: t("home.status.TIMED_OUT"), bgColor: "bg-red-600" },
    { value: "ABORTED", label: t("home.status.ABORTED"), bgColor: "bg-muted-foreground" },
  ];

  return (
    <>
      <div className="flex items-center gap-4 py-4">
        <Input
          placeholder={t("home.searchPlaceholder")}
          value={(table.getColumn("s3_key")?.getFilterValue() as string) ?? ""}
          onChange={(event) =>
            table.getColumn("s3_key")?.setFilterValue(event.target.value)
          }
          className="max-w-sm"
        />
        <Select
          value={(table.getColumn("status")?.getFilterValue() as string) ?? "all"}
          onValueChange={(value) => {
            table.getColumn("status")?.setFilterValue(value === "all" ? "" : value);
          }}
        >
          <SelectTrigger className="w-[220px]">
            <div className="flex items-center gap-3">
              {(() => {
                const currentValue = (table.getColumn("status")?.getFilterValue() as string) ?? "all";
                const selectedOption = statusOptions.find((option) => option.value === currentValue);
                if (selectedOption) {
                  return (
                    <>
                      <div className={`w-3 h-3 rounded-full ${selectedOption.bgColor} ${selectedOption.animate || ""}`} />
                      <span>{selectedOption.label}</span>
                    </>
                  );
                }
                return <SelectValue placeholder={t("home.status.all")} />;
              })()}
            </div>
          </SelectTrigger>
          <SelectContent>
            {statusOptions.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                <div className="flex items-center gap-3">
                  <div className={`w-3 h-3 rounded-full ${option.bgColor} ${option.animate || ""}`} />
                  <span>{option.label}</span>
                </div>
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="rounded-md border bg-white shadow-sm">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead key={header.id}>
                    {header.isPlaceholder
                      ? null
                      : flexRender(header.column.columnDef.header, header.getContext())}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows?.length ? (
              table.getRowModel().rows.map((row) => (
                <TableRow 
                  key={row.id} 
                  data-state={row.getIsSelected() && "selected"}
                  data-testid="job-row"
                  data-job-id={(row.original as any).id}
                >
                  {row.getVisibleCells().map((cell) => (
                    <TableCell key={cell.id}>
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={columns.length} className="h-24 text-center">
                  {t("table.noResults")}
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>
      <div className="mt-3 flex items-center justify-between">
        <div className="text-sm text-muted-foreground">
          {(() => {
            const total = table.getFilteredRowModel().rows.length;
            const pageIndex = table.getState().pagination?.pageIndex ?? 0;
            const pageSize = table.getState().pagination?.pageSize ?? 10;
            const start = total === 0 ? 0 : pageIndex * pageSize + 1;
            const end = Math.min(total, (pageIndex + 1) * pageSize);
            return t("table.showing", { start, end, total });
          })()}
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-sm">
            <span>{t("table.rowsPerPage")}</span>
            <Select
              value={String(table.getState().pagination?.pageSize ?? 10)}
              onValueChange={(value) => table.setPageSize(Number(value))}
            >
              <SelectTrigger className="h-9 w-20">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {[10, 20, 50].map((size) => (
                  <SelectItem key={size} value={String(size)}>
                    {size}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              onClick={() => table.previousPage()}
              disabled={!table.getCanPreviousPage()}
            >
              {t("table.previous")}
            </Button>
            <div className="text-sm">
              {t("table.pageOf", {
                page: (table.getState().pagination?.pageIndex ?? 0) + 1,
                total: table.getPageCount() || 1,
              })}
            </div>
            <Button
              variant="outline"
              onClick={() => table.nextPage()}
              disabled={!table.getCanNextPage()}
            >
              {t("table.next")}
            </Button>
          </div>
        </div>
      </div>
    </>
  );
}

interface DataTableSkeletonProps {
  columns?: number;
  rows?: number;
}

export function DataTableSkeleton({ columns = 5, rows = 7 }: DataTableSkeletonProps) {
  return (
    <div className="flex flex-col items-center justify-center">
      <div className="mt-4 flex w-full flex-col items-center gap-2">
        <Skeleton className="h-12 w-full bg-black bg-opacity-10" />
        {[...Array(rows)].map((_, rowIndex) => (
          <div key={rowIndex} className="flex w-full gap-2">
            {[...Array(columns)].map((_, colIndex) => (
              <Skeleton key={colIndex} className="h-10 w-full bg-black bg-opacity-10" />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
