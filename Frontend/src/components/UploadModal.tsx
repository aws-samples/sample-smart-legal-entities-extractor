/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { useTranslation } from "react-i18next";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Upload, FileText, X, Loader2 } from "lucide-react";

interface UploadModalProps {
  onSubmit: (file: File, language: string) => Promise<void>;
}

export function UploadModal({ onSubmit }: UploadModalProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [language, setLanguage] = useState("en");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) {
      setSelectedFile(file);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    maxFiles: 1,
    disabled: isSubmitting,
  });

  const handleSubmit = async () => {
    if (!selectedFile) return;

    setIsSubmitting(true);
    setUploadProgress(0);

    try {
      await onSubmit(selectedFile, language);
      setSelectedFile(null);
      setLanguage("en");
      setOpen(false);
    } catch (error) {
      console.error("Upload failed:", error);
    } finally {
      setIsSubmitting(false);
      setUploadProgress(0);
    }
  };

  const handleOpenChange = (newOpen: boolean) => {
    if (!isSubmitting) {
      setOpen(newOpen);
      if (!newOpen) {
        setSelectedFile(null);
      }
    }
  };

  const removeFile = () => {
    if (!isSubmitting) {
      setSelectedFile(null);
    }
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        <Button>
          <Upload className="mr-2 h-4 w-4" />
          {t("home.upload.sendContract")}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t("home.upload.sendContract")}</DialogTitle>
          <DialogDescription>
            {t("home.upload.modalDescription") || "Select a PDF document and choose the document language."}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Language selector */}
          <div className="space-y-2">
            <label className="text-sm font-medium">
              {t("home.upload.language") || "Document Language"}
            </label>
            <Select value={language} onValueChange={setLanguage} disabled={isSubmitting}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="en">English</SelectItem>
                <SelectItem value="pt_br">Português</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Drop zone */}
          <div
            {...getRootProps()}
            className={`
              border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors
              ${isDragActive && !isDragReject ? "border-blue-400 bg-blue-50" : ""}
              ${isDragReject ? "border-red-400 bg-red-50" : ""}
              ${!isDragActive && !isDragReject ? "border-border hover:border-foreground/40 hover:bg-secondary/50" : ""}
              ${isSubmitting ? "pointer-events-none opacity-50" : ""}
            `}
          >
            <input {...getInputProps()} />
            {selectedFile ? (
              <div className="flex flex-col items-center gap-2">
                <FileText className="h-10 w-10 text-blue-500" />
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium truncate max-w-[200px]">
                    {selectedFile.name}
                  </span>
                  {!isSubmitting && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        removeFile();
                      }}
                      className="text-muted-foreground hover:text-foreground"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  )}
                </div>
                {isSubmitting && <Progress value={uploadProgress} className="w-full mt-2" />}
              </div>
            ) : (
              <div className="flex flex-col items-center gap-2">
                <Upload className="h-10 w-10 text-muted-foreground" />
                <span className="text-sm text-muted-foreground">
                  {isDragActive
                    ? isDragReject
                      ? t("home.upload.pdfOnly")
                      : t("home.upload.dropHere")
                    : t("home.upload.dragOrClick") || "Drag & drop or click to select"}
                </span>
                <span className="text-xs text-muted-foreground">{t("home.upload.pdfOnly")}</span>
              </div>
            )}
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => handleOpenChange(false)} disabled={isSubmitting}>
            {t("common.cancel") || "Cancel"}
          </Button>
          <Button onClick={handleSubmit} disabled={!selectedFile || isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                {t("home.upload.uploading") || "Uploading..."}
              </>
            ) : (
              t("home.upload.submit") || "Submit"
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
