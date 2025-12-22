/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useParams } from "react-router";
import { use, Suspense, useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Document, Page, pdfjs } from 'react-pdf';
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';
import { JobDetails } from "@/types";
import { getDocument, getJob } from "@/lib/api";
import { s3KeyToFilename } from "@/lib/utils";

// Set up PDF.js worker using CDN
pdfjs.GlobalWorkerOptions.workerSrc = `//unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import { Skeleton } from "@/components/ui/skeleton";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  ZoomIn,
  ZoomOut,
  Maximize,
  Bot,
} from "lucide-react";

import { JsonDataViewer } from "@/components/JsonDataViewer";
import { ContractDataFormBR } from "@/components/ContractDataFormBR";
import { ContractDataFormUS } from "@/components/ContractDataFormUS";

// Resolved header component using React 19 use()
function ResolvedHeader({ jobPromise }: { jobPromise: Promise<JobDetails> }) {
  const { t } = useTranslation();
  const job = use(jobPromise);
  return (
    <div className="truncate leading-relaxed" title={s3KeyToFilename(job.s3_key)}>
      {t("job.contract")}: {s3KeyToFilename(job.s3_key)}
    </div>
  );
}

export default function Jobs() {
  const { t, i18n } = useTranslation();
  const { jobId } = useParams<{ jobId: string }>();
  const [jobPromise] = useState<Promise<JobDetails>>(() => getJob(jobId!));
  const [numPages, setNumPages] = useState<number>(0);
  const [pageNumber, setPageNumber] = useState<number>(1);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [scale, setScale] = useState<number>(1.0);
  const [jsonData, setJsonData] = useState<any>(null);
  const [jobData, setJobData] = useState<JobDetails | null>(null);
  const [isReasoningOpen, setIsReasoningOpen] = useState<boolean>(false);
  const [viewMode, setViewMode] = useState<'json' | 'form'>('form');
  const [pdfFile, setPdfFile] = useState<ArrayBuffer | string | null>(null);
  const [pdfLoading, setPdfLoading] = useState<boolean>(true);

  // Load JSON data from job results
  useEffect(() => {
    const loadJsonData = async () => {
      try {
        const jobDetails = await jobPromise;
        setJobData(jobDetails);
        
        if (jobDetails.results) {
          const parsedResults = typeof jobDetails.results === 'string' 
            ? JSON.parse(jobDetails.results) 
            : jobDetails.results;
          setJsonData(parsedResults);
        }
      } catch (error) {
        console.error('Error loading job data:', error);
      }
    };

    loadJsonData();
  }, [jobPromise]);

  // Load PDF document from API
  useEffect(() => {
    let isCancelled = false;
    
    const loadPdfDocument = async () => {
      try {
        setPdfLoading(true);
        setError(null);
        
        const jobDetails = await jobPromise;
        if (isCancelled) return;
        
        const s3_key = jobDetails.s3_key;
        
        const response = await getDocument(s3_key);
        
        if (isCancelled) return;
        
        if (response && response.body && response.body.arrayBuffer) {
          const arrayBuffer = await response.body.arrayBuffer();
          setPdfFile(arrayBuffer);
        } else {
          setError("Failed to load PDF from API");
        }
      } catch (error) {
        if (!isCancelled) {
          setError(`Failed to load PDF: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
      } finally {
        if (!isCancelled) {
          setPdfLoading(false);
        }
      }
    };

    loadPdfDocument();
    
    return () => {
      isCancelled = true;
    };
  }, [jobPromise]);

  // Zoom levels
  const minScale = 0.5;
  const maxScale = 3.0;
  const scaleStep = 0.25;

  function onDocumentLoadSuccess({ numPages }: { numPages: number }) {
    setNumPages(numPages);
    setLoading(false);
    setError(null);
  }

  function onDocumentLoadError(error: Error) {
    console.error('PDF loading error:', error);
    setError('Failed to load PDF document');
    setLoading(false);
  }

  function handleZoomIn() {
    setScale(prev => Math.min(maxScale, prev + scaleStep));
  }

  function handleZoomOut() {
    setScale(prev => Math.max(minScale, prev - scaleStep));
  }

  function handleResetZoom() {
    setScale(1.0);
  }

  // Calculate width based on scale
  const baseWidth = 600;
  const currentWidth = baseWidth * scale;

  return (
    <div className="grid grid-cols-12 gap-6">
      {/* PDF Viewer - Left Side (Reduced width) */}
      <div className="col-span-12 lg:col-span-6">
        <Card>
          <CardHeader>
            <CardTitle>
              <Suspense fallback={<Skeleton className="h-6 w-48" />}>
                <ResolvedHeader jobPromise={jobPromise} />
              </Suspense>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-col items-center">
              {/* Zoom Controls - Centered */}
              {!error && !pdfLoading && pdfFile && (
                <div className="flex justify-center w-full mb-4">
                  <div className="flex items-center gap-2 p-2 bg-secondary rounded-lg">
                    <button
                      onClick={handleZoomOut}
                      disabled={scale <= minScale || loading || pdfLoading || !pdfFile}
                      className="flex items-center gap-1 px-2 py-1 bg-white border rounded hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                      title={t("job.zoomOut")}
                    >
                      <ZoomOut size={16} />
                    </button>
                    
                    <span className="text-sm font-medium min-w-[60px] text-center">
                      {Math.round(scale * 100)}%
                    </span>
                    
                    <button
                      onClick={handleZoomIn}
                      disabled={scale >= maxScale || loading || pdfLoading || !pdfFile}
                      className="flex items-center gap-1 px-2 py-1 bg-white border rounded hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                      title={t("job.zoomIn")}
                    >
                      <ZoomIn size={16} />
                    </button>
                    
                    <button
                      onClick={handleResetZoom}
                      disabled={loading || pdfLoading || !pdfFile}
                      className="flex items-center gap-1 px-2 py-1 bg-white border rounded hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed transition-colors ml-2"
                      title={t("job.resetZoom")}
                    >
                      <Maximize size={16} />
                      <span className="text-xs">{t("common.reset")}</span>
                    </button>
                  </div>
                </div>
              )}

              {/* PDF Document Container with Scrolling */}
              <div className="border rounded-lg shadow-sm bg-white w-full">
                {error ? (
                  <div className="flex items-center justify-center h-96 w-full text-red-500 bg-red-50 border border-red-200 rounded">
                    <div className="text-center">
                      <AlertTriangle size={48} className="mx-auto mb-2" />
                      <p className="font-medium">{t("job.pdfLoadError")}</p>
                      <p className="text-sm text-red-400 mt-1">{t("job.pdfLoadErrorDetail")}</p>
                    </div>
                  </div>
                ) : pdfLoading ? (
                  <div className="p-4">
                    <Skeleton className="h-80 w-full mb-4" />
                    <p className="text-sm text-muted-foreground text-center">{t("job.loadingPdf")}</p>
                  </div>
                ) : pdfFile ? (
                  <div 
                    className="overflow-auto max-h-[600px] flex justify-center pdf-scroll-container"
                  >
                    <Document
                      file={pdfFile}
                      onLoadSuccess={onDocumentLoadSuccess}
                      onLoadError={onDocumentLoadError}
                      loading={
                        <div className="text-center">
                          <Skeleton className="h-80 mb-4" style={{ width: currentWidth }} />
                          <p className="text-sm text-muted-foreground">{t("job.loadingPdf")}</p>
                        </div>
                      }
                    >
                      <Page 
                        pageNumber={pageNumber} 
                        width={currentWidth}
                        renderTextLayer={false}
                        renderAnnotationLayer={false}
                        loading={
                          <Skeleton className="h-96" style={{ width: currentWidth }} />
                        }
                      />
                    </Document>
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-96 w-full text-muted-foreground bg-secondary border border-border rounded">
                    <div className="text-center">
                      <AlertTriangle size={48} className="mx-auto mb-2" />
                      <p className="font-medium">No PDF available</p>
                      <p className="text-sm text-muted-foreground mt-1">Unable to load the document</p>
                    </div>
                  </div>
                )}
              </div>
              
              {/* PDF Navigation Controls */}
              {numPages > 0 && !error && !pdfLoading && pdfFile && (
                <div className="flex items-center gap-4 mt-4 p-2 bg-secondary rounded-lg">
                  <button
                    onClick={() => setPageNumber(Math.max(1, pageNumber - 1))}
                    disabled={pageNumber <= 1 || loading || pdfLoading || !pdfFile}
                    className="flex items-center gap-1 px-3 py-1 bg-white border rounded hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                    title={t("job.previousPage")}
                  >
                    <ChevronLeft size={16} />
                    {t("common.previous")}
                  </button>
                  
                  <span className="text-sm font-medium min-w-[100px] text-center">
                    {t("job.pageOf", { page: pageNumber, total: numPages })}
                  </span>
                  
                  <button
                    onClick={() => setPageNumber(Math.min(numPages, pageNumber + 1))}
                    disabled={pageNumber >= numPages || loading || pdfLoading || !pdfFile}
                    className="flex items-center gap-1 px-3 py-1 bg-white border rounded hover:bg-secondary disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                    title={t("job.nextPage")}
                  >
                    {t("common.next")}
                    <ChevronRight size={16} />
                  </button>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Right Sidebar - Contract Data with View Toggle */}
      <div className="col-span-12 flex flex-col gap-4 lg:col-span-6" style={{ height: 'calc(100vh - 2rem)' }}>
        {/* View Mode Toggle */}
        <div className="flex gap-2 justify-between">
          <div className="flex gap-2">
            <Button
              variant={viewMode === 'form' ? 'default' : 'outline'}
              size="sm"
              onClick={() => setViewMode('form')}
            >
              {t("job.formView")}
            </Button>
            <Button
              variant={viewMode === 'json' ? 'default' : 'outline'}
              size="sm"
              onClick={() => setViewMode('json')}
            >
              {t("job.jsonView")}
            </Button>
          </div>
          {jobData?.reasoning && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsReasoningOpen(true)}
              className="flex items-center gap-1"
            >
              <Bot className="h-4 w-4" />
              {t("job.reasoning")}
            </Button>
          )}
        </div>

        {/* Contract Data Viewer */}
        <div className="flex-1 overflow-hidden">
          {jsonData ? (
            <div className="h-full overflow-y-auto">
              {viewMode === 'form' ? (
                jobData?.contract_type === 'us_incorporation' ? (
                  <ContractDataFormUS data={jsonData} />
                ) : jobData?.contract_type === 'br_sociedade_limitada' ? (
                  <ContractDataFormBR data={jsonData} />
                ) : null
              ) : (
                <JsonDataViewer data={jsonData} />
              )}
            </div>
          ) : (
            <Card className="h-full">
              <CardHeader>
                <CardTitle>{t("job.contractData")}</CardTitle>
              </CardHeader>
              <CardContent>
                <Skeleton className="h-96 bg-muted" />
              </CardContent>
            </Card>
          )}
        </div>
      </div>

      {/* AI Disclaimer Footer */}
      <div className="col-span-12 py-4 text-right">
        <p className="text-xs text-muted-foreground">
          {t("aiDisclaimer.text")}{" "}
          <a
            href="https://aws.amazon.com/ai/responsible-ai/policy/"
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-500 hover:text-blue-700"
          >
            {t("aiDisclaimer.linkText")}
          </a>
        </p>
      </div>

      {/* Side Panel for Reasoning */}
      <Sheet open={isReasoningOpen} onOpenChange={setIsReasoningOpen}>
        <SheetContent side="right" className="w-96 sm:max-w-md flex flex-col" overlayClassName="bg-black/20" belowNavbar>
          <SheetHeader>
            <SheetTitle className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-blue-600" />
              {t("job.reasoning")}
            </SheetTitle>
          </SheetHeader>
          <div className="mt-4 flex-1 overflow-y-auto min-h-0">
            <div className="bg-secondary text-foreground p-4 rounded-lg text-sm whitespace-pre-wrap border">
              {jobData?.reasoning}
            </div>
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
