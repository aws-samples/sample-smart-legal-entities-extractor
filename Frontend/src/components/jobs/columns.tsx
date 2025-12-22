/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { ColumnDef } from "@tanstack/react-table";
import { Badge } from "@/components/ui/badge";
import { ArrowUpDown, FileText } from "lucide-react";
import { Link } from "react-router";
import { Button } from "../ui/button";
import { Job } from "@/types";
import { s3KeyToFilename, formatDateTimeToBrazilian } from "@/lib/utils";
import type { TFunction } from "i18next";

const statusClassNames: Record<string, string> = {
  RUNNING: "bg-black hover:bg-black animate-pulse",
  SUCCEEDED: "bg-lime-600 hover:bg-lime-600",
  FAILED: "bg-red-600 hover:bg-red-600",
  TIMED_OUT: "bg-red-600 hover:bg-red-600",
  ABORTED: "bg-muted-foreground hover:bg-muted-foreground",
};

export const getColumns = (t: TFunction): ColumnDef<Job>[] => [
  {
    accessorKey: "s3_key",
    filterFn: (row, _columnId, filterValue) => {
      const filename = s3KeyToFilename(row.original.s3_key);
      return filename.toLowerCase().includes(filterValue.toLowerCase());
    },
    header: ({ column }) => (
      <Button
        variant="ghost"
        onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
      >
        {t("jobs.columns.filename")}
        <ArrowUpDown className="ml-2 h-4 w-4" />
      </Button>
    ),
    cell: ({ row }) => {
      const { status, s3_key, id } = row.original;
      if (status === "SUCCEEDED") {
        return (
          <Link to={`/jobs/${id}`} className="flex items-center gap-2">
            <FileText size={18} />
            <span className="font-medium text-blue-600">{s3KeyToFilename(s3_key)}</span>
          </Link>
        );
      }
      return (
        <div className="flex items-center gap-2 text-muted-foreground">
          <FileText size={18} />
          <span className="italic">{s3KeyToFilename(s3_key)}</span>
        </div>
      );
    },
  },
  {
    accessorKey: "start_date",
    header: ({ column }) => (
      <Button
        variant="ghost"
        onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
      >
        {t("jobs.columns.sentAt")}
        <ArrowUpDown className="ml-2 h-4 w-4" />
      </Button>
    ),
    cell: ({ row }) => {
      const rowDate = row.getValue("start_date");
      return rowDate ? formatDateTimeToBrazilian(rowDate as string) : null;
    },
  },
  {
    accessorKey: "end_date",
    header: ({ column }) => (
      <Button
        variant="ghost"
        onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
      >
        {t("jobs.columns.finishedAt")}
        <ArrowUpDown className="ml-2 h-4 w-4" />
      </Button>
    ),
    cell: ({ row }) => {
      const rowDate = row.getValue("end_date");
      return rowDate ? formatDateTimeToBrazilian(rowDate as string) : null;
    },
  },
  {
    accessorKey: "status",
    header: ({ column }) => (
      <div className="flex justify-center">
        <Button
          variant="ghost"
          onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
        >
          {t("jobs.columns.status")}
          <ArrowUpDown className="ml-2 h-4 w-4" />
        </Button>
      </div>
    ),
    cell: ({ row }) => {
      const status = row.getValue<string>("status");
      const jobId = row.original.id;
      return (
        <div className="flex justify-center">
          <Badge 
            className={`py-0.5 text-[11px] uppercase ${statusClassNames[status]}`}
            data-testid="job-status"
            data-status={status}
            data-job-id={jobId}
          >
            {t(`home.status.${status}`)}
          </Badge>
        </div>
      );
    },
  },
];
