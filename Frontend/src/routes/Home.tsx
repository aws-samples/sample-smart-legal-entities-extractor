/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useState, useCallback, useEffect } from "react";
import { useDropzone } from "react-dropzone";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";

import { getColumns } from "@/components/jobs/columns";
import {
  DataTable as JobsTable,
  DataTableSkeleton,
} from "@/components/jobs/data-table";
import { createJob, uploadDocument, getJobs } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { RefreshCcw, Upload, FileText, X } from "lucide-react";
import { Job } from "@/types";

export default function Home() {
  const { t } = useTranslation();
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadingFileName, setUploadingFileName] = useState<string>("");
  const [uploadError, setUploadError] = useState<string>("");

  const loadJobs = useCallback(async () => {
    try {
      const data = await getJobs();
      setJobs(data);
    } catch (error) {
      console.error("Failed to load jobs:", error);
      toast.error(t("error.loadJobs"));
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, [t]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  const refresh = useCallback(() => {
    setIsRefreshing(true);
    loadJobs();
  }, [loadJobs]);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    const normalizedFilename = file.name.normalize("NFC");
    
    setIsUploading(true);
    setUploadingFileName(normalizedFilename);
    setUploadProgress(0);
    setUploadError("");
    
    try {
      await uploadDocument(file, normalizedFilename, (progress) => {
        setUploadProgress(progress);
      });
      
      await createJob(normalizedFilename);
      
      toast.success(t("upload.success"), { description: normalizedFilename });
      refresh();
    } catch (error) {
      console.error("Upload failed:", error);
      const errorMessage = error instanceof Error ? error.message : "Upload failed";
      setUploadError(errorMessage);
      toast.error(t("upload.error"), { description: errorMessage });
    } finally {
      setTimeout(() => {
        setIsUploading(false);
        setUploadProgress(0);
        setUploadingFileName("");
        setUploadError("");
      }, 2000);
    }
  }, [refresh, t]);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"]
    },
    maxFiles: 1,
    disabled: isUploading
  });

  return (
    <div>
      <div className="mb-3 flex justify-between items-center">
        <div className="flex gap-3">
          <Button
            variant="outline"
            onClick={refresh}
            disabled={isRefreshing}
            data-testid="refresh-jobs-button"
          >
            <span className={isRefreshing ? "animate-spin" : ""}>
              <RefreshCcw className="-scale-x-100" />
            </span>
          </Button>
        </div>
        
        <div className="flex items-center gap-3">
          <div
            {...getRootProps()}
            className={`
              relative border border-dashed rounded px-3 py-2 cursor-pointer transition-colors min-w-[280px] h-10 flex items-center
              ${isDragActive && !isDragReject ? "border-blue-400 bg-blue-50 dark:bg-blue-950" : ""}
              ${isDragReject ? "border-red-400 bg-red-50 dark:bg-red-950" : ""}
              ${isUploading ? "opacity-50 cursor-not-allowed" : "hover:border-gray-400"}
            `}
          >
            <input {...getInputProps()} data-testid="file-upload-input" />
            
            {isUploading ? (
              <div className="flex items-center gap-2 w-full">
                <FileText className="h-4 w-4 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-xs truncate mb-1">{uploadingFileName}</div>
                  <Progress value={uploadProgress} className="h-1" />
                </div>
                {uploadError && (
                  <X className="h-4 w-4 text-red-500 flex-shrink-0" />
                )}
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Upload className="h-4 w-4" />
                <span className="text-sm">
                  {isDragActive
                    ? t("home.upload.dropHere")
                    : t("home.upload.dragOrClick")}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {isLoading ? (
        <DataTableSkeleton />
      ) : jobs ? (
        <JobsTable columns={getColumns(t)} data={jobs} />
      ) : null}

      <div className="py-8 text-right">
        <div className="text-xs text-muted-foreground">
          {t("aiDisclaimer.text")}{" "}
          <a
            href="https://aws.amazon.com/ai/responsible-ai/policy/"
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-500 hover:text-blue-700"
          >
            {t("aiDisclaimer.linkText")}
          </a>
        </div>
      </div>
    </div>
  );
}
