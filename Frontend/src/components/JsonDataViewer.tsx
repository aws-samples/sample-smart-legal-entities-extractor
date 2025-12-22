/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Search, Copy, Eye, EyeOff, ChevronDown, ChevronRight, FileText } from 'lucide-react';
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface JsonDataViewerProps {
  data: any;
}

export const JsonDataViewer = ({ data }: JsonDataViewerProps) => {
  const { t } = useTranslation();
  const [searchTerm, setSearchTerm] = useState('');
  
  // Helper function to generate all possible paths dynamically
  const generateAllPaths = (obj: any, prefix = 'root', paths = new Set<string>()): Set<string> => {
    paths.add(prefix);
    
    if (obj && typeof obj === 'object') {
      if (Array.isArray(obj)) {
        obj.forEach((item, index) => {
          generateAllPaths(item, `${prefix}.${index}`, paths);
        });
      } else {
        Object.keys(obj).forEach(key => {
          generateAllPaths(obj[key], `${prefix}.${key}`, paths);
        });
      }
    }
    
    return paths;
  };

  // Dynamically expand ALL paths by default
  const [expandedPaths, setExpandedPaths] = useState<Set<string>>(() => 
    generateAllPaths(data)
  );
  
  const [showSources, setShowSources] = useState(false);

  const toggleExpanded = (path: string) => {
    const newExpanded = new Set(expandedPaths);
    if (newExpanded.has(path)) {
      newExpanded.delete(path);
    } else {
      newExpanded.add(path);
    }
    setExpandedPaths(newExpanded);
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(JSON.stringify(data, null, 2));
  };

  const renderJsonValue = (value: any, path: string): React.ReactNode => {
    if (value === null || value === undefined) {
      return <span className="text-muted-foreground">null</span>;
    }

    if (typeof value === 'string') {
      const isHighlighted = searchTerm && value.toLowerCase().includes(searchTerm.toLowerCase());
      return (
        <span className={`text-green-600 ${isHighlighted ? 'bg-yellow-200' : ''}`}>
          "{value}"
        </span>
      );
    }

    if (typeof value === 'number' || typeof value === 'boolean') {
      return <span className="text-blue-600">{String(value)}</span>;
    }

    if (Array.isArray(value)) {
      const isExpanded = expandedPaths.has(path);
      return (
        <div>
          <button
            onClick={() => toggleExpanded(path)}
            className="text-foreground/80 hover:text-foreground flex items-center gap-1"
          >
            {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
          {isExpanded && (
            <div className="ml-4 border-l border-border pl-4 mt-2">
              {value.map((item, index) => (
                <div key={index} className="mb-2">
                  <span className="text-muted-foreground font-mono text-sm">[{index + 1}]:</span>
                  <div className="ml-4">
                    {renderJsonValue(item, `${path}.${index}`)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      );
    }

    if (typeof value === 'object') {
      const isExpanded = expandedPaths.has(path);
      const keys = Object.keys(value);
      
      return (
        <div>
          <button
            onClick={() => toggleExpanded(path)}
            className="text-foreground/80 hover:text-foreground flex items-center gap-1"
          >
            {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
          {isExpanded && (
            <div className="ml-4 border-l border-border pl-4 mt-2">
              {keys.map((objKey) => {
                const isHighlighted = searchTerm && objKey.toLowerCase().includes(searchTerm.toLowerCase());
                // Hide 'fonte' (pt_br) and 'source' (en) fields if showSources is false
                if (!showSources && (objKey === 'fonte' || objKey === 'source')) {
                  return null;
                }
                return (
                  <div key={objKey} className="mb-2">
                    <span className={`text-purple-600 font-mono text-sm ${isHighlighted ? 'bg-yellow-200' : ''}`}>
                      "{objKey}":
                    </span>
                    <div className="ml-4">
                      {renderJsonValue(value[objKey], `${path}.${objKey}`)}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      );
    }

    return <span>{String(value)}</span>;
  };

  return (
    <Card className="h-full flex flex-col">
      <CardHeader className="flex-shrink-0 px-8 space-y-4">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <FileText size={20} />
            {t("job.contractDataJson")}
          </CardTitle>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowSources(!showSources)}
            >
              {showSources ? <EyeOff size={16} /> : <Eye size={16} />}
              <span className="ml-2">{t('json.sources')}</span>
            </Button>
            <Button variant="outline" size="sm" onClick={copyToClipboard}>
              <Copy size={16} />
              <span className="ml-2">{t('json.copy')}</span>
            </Button>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Search size={16} className="text-muted-foreground" />
          <Input
            placeholder={t('json.searchPlaceholder')}
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="text-sm"
          />
        </div>
      </CardHeader>
      <CardContent className="flex-1 overflow-hidden p-0">
        <div className="font-mono text-sm bg-secondary h-full overflow-auto p-4">
          {renderJsonValue(data, 'root')}
        </div>
      </CardContent>
    </Card>
  );
};
