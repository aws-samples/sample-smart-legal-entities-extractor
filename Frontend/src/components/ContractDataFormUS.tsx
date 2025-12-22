/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { useTranslation } from 'react-i18next';
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Building, User, Shield, Calendar, FileText, ChevronDown, ChevronRight, Info, PenTool } from 'lucide-react';

interface ContractDataFormUSProps {
  data: any;
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return null;
  const date = new Date(dateStr);
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
};

const getLimitationBadgeColor = (type: string) => {
  switch (type) {
    case "Requires prior approval":
      return "bg-yellow-100 text-yellow-800 border-yellow-200";
    case "Requires co-signature":
      return "bg-blue-100 text-blue-800 border-blue-200";
    case "Total prohibition":
      return "bg-red-100 text-red-800 border-red-200";
    case "Time limited":
      return "bg-orange-100 text-orange-800 border-orange-200";
    default:
      return "bg-secondary text-foreground border-border";
  }
};

const getGovernanceBadgeColor = (type: string) => {
  switch (type) {
    case "Shareholders Meeting":
      return "bg-purple-100 text-purple-800 border-purple-200";
    case "Board Meeting":
      return "bg-indigo-100 text-indigo-800 border-indigo-200";
    case "Board of Officers":
      return "bg-blue-100 text-blue-800 border-blue-200";
    case "General Assembly":
      return "bg-green-100 text-green-800 border-green-200";
    default:
      return "bg-secondary text-foreground border-border";
  }
};

const formatTerm = (term: any) => {
  if (!term) return 'Not specified';
  const termData = term.value || term;
  
  const startDate = formatDate(termData.start_date);
  const endDate = formatDate(termData.end_date);
  
  if (startDate && endDate) return `${startDate} - ${endDate}`;
  if (startDate && termData.is_active) return `${startDate} - present`;
  if (startDate) return `Since ${startDate}`;
  if (termData.dates_not_found) return 'Dates not found';
  return 'Undetermined';
};

const SourceInfo = ({ source }: { source: any }) => {
  const { t } = useTranslation();
  if (!source) return null;
  
  return (
    <Collapsible>
      <CollapsibleTrigger className="flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800 mt-1">
        <Info size={12} />
        <span>{t('form.showSource')}</span>
        <ChevronRight size={12} className="transition-transform group-data-[state=open]:rotate-90" />
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-2 p-3 bg-blue-50 border border-blue-200 rounded-md">
        <div className="space-y-2 text-xs">
          {source.article && (
            <div>
              <span className="font-medium text-blue-800">Article:</span>
              <div className="text-blue-700 mt-1">{source.article}</div>
            </div>
          )}
          {source.excerpt && (
            <div>
              <span className="font-medium text-blue-800">Excerpt:</span>
              <div className="text-blue-700 mt-1 italic">"{source.excerpt}"</div>
            </div>
          )}
          {source.rationale && (
            <div>
              <span className="font-medium text-blue-800">Rationale:</span>
              <div className="text-blue-700 mt-1">{source.rationale}</div>
            </div>
          )}
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
};

export const ContractDataFormUS = ({ data }: ContractDataFormUSProps) => {
  const { t } = useTranslation();
  if (!data) return null;

  return (
    <Card className="w-full max-w-none">
      <CardHeader className="px-8 pt-8">
        <CardTitle className="flex items-center gap-2">
          <FileText size={20} />
          {t("job.contractData")}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6 px-8">
        
        {/* Corporation Information */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-3">
            <Building size={18} className="text-blue-600" />
            <h3 className="text-lg font-semibold">{t('form.companyInfo')}</h3>
          </div>
          
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.corporateName')}</label>
              <Input value={data.corporation?.name || ''} readOnly className="bg-secondary border-border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.ein')}</label>
              <Input value={data.corporation?.ein || t('form.notInformed')} readOnly className="bg-secondary border-border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.stateOfIncorporation')}</label>
              <Input value={data.corporation?.state_of_incorporation || t('form.notInformed')} readOnly className="bg-secondary border-border" />
            </div>
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.address')}</label>
              <Input value={data.corporation?.registered_address || t('form.notInformed')} readOnly className="bg-secondary border-border" />
            </div>
          </div>
        </div>

        <div className="border-t border-border"></div>

        {/* Certificate Information */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-3">
            <Calendar size={18} className="text-green-600" />
            <h3 className="text-lg font-semibold">{t('form.contractInfo')}</h3>
          </div>
          <div>
            <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.filingDate')}</label>
            <Input value={formatDate(data.certificate?.filing_date?.value) || ''} readOnly className="bg-secondary border-border" />
            <SourceInfo source={data.certificate?.filing_date?.source} />
          </div>
        </div>

        <div className="border-t border-border"></div>

        {/* Officers */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-3">
            <User size={18} className="text-purple-600" />
            <h3 className="text-lg font-semibold">{t('form.officers')} ({data.officers?.length || 0})</h3>
          </div>
          
          {data.officers?.map((officer: any, index: number) => (
            <Collapsible key={index} defaultOpen={false}>
              <div className="border-2 rounded-lg bg-secondary/50 shadow-sm">
                <CollapsibleTrigger className="w-full p-6 pb-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <User size={16} className="text-purple-600" />
                      <h4 className="text-md font-semibold">{officer.full_name}</h4>
                      {officer.title?.value && (
                        <Badge variant="outline" className="ml-2">{officer.title.value}</Badge>
                      )}
                    </div>
                    <ChevronDown size={16} className="text-muted-foreground transition-transform group-data-[state=closed]:rotate-180" />
                  </div>
                </CollapsibleTrigger>
                
                <CollapsibleContent>
                  <div className="px-6 pb-6">
                    <div className="border-b border-border mb-4"></div>
                    <div className="space-y-3">
                      <div>
                        <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.name')}</label>
                        <Input value={officer.full_name || ''} readOnly className="bg-white border-border" />
                      </div>
                      
                      {officer.title && (
                        <div>
                          <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.position')}</label>
                          <Input value={officer.title?.value || ''} readOnly className="bg-white border-border" />
                          <SourceInfo source={officer.title?.source} />
                        </div>
                      )}
                      
                      <div>
                        <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.term')}</label>
                        <div className="flex items-center gap-2">
                          <Input value={formatTerm(officer.term)} readOnly className="bg-white border-border" />
                          {officer.term?.value?.is_active && (
                            <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">Active</Badge>
                          )}
                        </div>
                        <SourceInfo source={officer.term?.source} />
                      </div>

                      {officer.default_governance_restriction && (
                        <div>
                          <label className="block text-sm font-medium text-foreground/80 mb-1">{t('form.governanceBody')}</label>
                          <Input
                            value={officer.default_governance_restriction?.value?.description || officer.default_governance_restriction?.value?.type || t('form.notSpecified')}
                            readOnly
                            className="bg-red-50 border-red-200 text-red-800"
                          />
                          <SourceInfo source={officer.default_governance_restriction?.source} />
                        </div>
                      )}

                      {/* Powers */}
                      {officer.powers && officer.powers.length > 0 && (
                        <div className="mt-4">
                          <Collapsible defaultOpen={false}>
                            <CollapsibleTrigger className="flex items-center gap-2 mb-3 w-full text-left hover:bg-secondary p-2 rounded transition-colors">
                              <Shield size={16} className="text-orange-600" />
                              <label className="block text-sm font-medium">{t('form.powers')} ({officer.powers.length})</label>
                              <ChevronDown className="h-4 w-4 ml-auto transition-transform duration-200" />
                            </CollapsibleTrigger>
                            
                            <CollapsibleContent>
                              <div className="space-y-3">
                                {officer.powers.map((power: any, pIndex: number) => (
                                  <div key={pIndex} className="border rounded-md p-3 bg-white">
                                    <div className="space-y-2">
                                      <div>
                                        <label className="block text-xs font-medium text-muted-foreground mb-1">{t('form.powers')}</label>
                                        <Input value={power.value?.name || ''} readOnly className="text-sm bg-secondary border-border" />
                                        <SourceInfo source={power.source} />
                                      </div>
                                      
                                      {power.value?.limitation && (
                                        <div>
                                          <div className="flex items-center gap-2 mb-1">
                                            <label className="block text-xs font-medium text-muted-foreground">{t('form.limitation')}</label>
                                            {power.value.limitation.type && (
                                              <Badge variant="outline" className={`text-xs ${getLimitationBadgeColor(power.value.limitation.type)}`}>
                                                {power.value.limitation.type}
                                              </Badge>
                                            )}
                                          </div>
                                          <Input
                                            value={power.value.limitation.description || power.value.limitation.limit_value || t('form.notSpecified')}
                                            readOnly
                                            className="text-sm bg-amber-50 border-amber-200 text-amber-800"
                                          />
                                        </div>
                                      )}
                                      
                                      {power.value?.governance_restrictions && power.value.governance_restrictions.length > 0 && (
                                        <div>
                                          <label className="block text-xs font-medium text-muted-foreground mb-1">Governance Restrictions</label>
                                          {power.value.governance_restrictions
                                            .filter((r: any, i: number, arr: any[]) => arr.findIndex(x => x?.description === r?.description) === i)
                                            .map((restriction: any, rIndex: number) => (
                                              <div key={rIndex} className="mt-1">
                                                <div className="flex items-center gap-2 mb-1">
                                                  {restriction.type && (
                                                    <Badge variant="outline" className={`text-xs ${getGovernanceBadgeColor(restriction.type)}`}>
                                                      {restriction.type}
                                                    </Badge>
                                                  )}
                                                  {restriction.minimum_signatures && (
                                                    <Badge variant="outline" className="text-xs bg-secondary flex items-center gap-1">
                                                      <PenTool size={10} />
                                                      {restriction.minimum_signatures} signature{restriction.minimum_signatures > 1 ? 's' : ''}
                                                    </Badge>
                                                  )}
                                                </div>
                                                <Input value={restriction.description || ''} readOnly className="text-sm bg-red-50 border-red-200 text-red-800" />
                                              </div>
                                            ))}
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            </CollapsibleContent>
                          </Collapsible>
                        </div>
                      )}
                    </div>
                  </div>
                </CollapsibleContent>
              </div>
            </Collapsible>
          ))}
        </div>
      </CardContent>
    </Card>
  );
};
