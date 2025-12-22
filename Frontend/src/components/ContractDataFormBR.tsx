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
import { formatDateOnlyToBrazilian } from "@/lib/utils";

interface ContractDataFormProps {
  data: any;
}

// Helper function to format limitation information (main content)
const formatLimitacao = (limitacao: any) => {
  if (!limitacao) return '';
  
  // Prioritize description if available
  if (limitacao.descricao) {
    return limitacao.descricao;
  }
  
  // If no description but there's a valor_limite, show it
  if (limitacao.valor_limite) {
    return limitacao.valor_limite;
  }
  
  return 'Limitação não especificada';
};

// Helper function to get badge color for limitation type
const getLimitacaoBadgeColor = (tipo: string) => {
  switch (tipo) {
    case "Exige aprovação prévia":
      return "bg-yellow-100 text-yellow-800 border-yellow-200";
    case "Exige assinatura de outro cargo":
      return "bg-blue-100 text-blue-800 border-blue-200";
    case "Vedação total ao ato":
      return "bg-red-100 text-red-800 border-red-200";
    case "Prazo Limitado":
    case "PrazoLimitadoSemValorDefinido":
      return "bg-orange-100 text-orange-800 border-orange-200";
    case "Outro":
      return "bg-secondary text-foreground border-border";
    default:
      return "bg-secondary text-foreground border-border";
  }
};

// Helper function to get badge color for governance restriction type
const getGovernanceBadgeColor = (tipo: string) => {
  switch (tipo) {
    case "Reunião de Sócios":
      return "bg-purple-100 text-purple-800 border-purple-200";
    case "Reunião de Diretoria":
      return "bg-indigo-100 text-indigo-800 border-indigo-200";
    case "Conselho de Administração":
      return "bg-blue-100 text-blue-800 border-blue-200";
    case "Assembleia Geral":
      return "bg-green-100 text-green-800 border-green-200";
    case "Outro":
      return "bg-secondary text-foreground border-border";
    default:
      return "bg-secondary text-foreground border-border";
  }
};

// Helper function to format governance restrictions
const formatGovernanceRestriction = (restriction: any, t: any) => {
  if (!restriction) return t('form.noDefaultRestriction');
  
  // If it's a simple string, return it
  if (typeof restriction === 'string') return restriction;
  
  // Handle object structure with valor property
  if (typeof restriction === 'object') {
    const restrictionData = restriction.valor || restriction;
    
    if (restrictionData.descricao) {
      return restrictionData.descricao;
    }
    
    // Fallback to constructing description from available fields
    if (restrictionData.numero_minimo_assinaturas && restrictionData.composicao_assinaturas) {
      return `${t('form.requires')} ${restrictionData.numero_minimo_assinaturas} ${t('form.signatures')}: ${restrictionData.composicao_assinaturas}`;
    }
  }
  
  return t('form.noDefaultRestriction');
};

// Helper function to format mandate duration
const formatMandateDuration = (mandato: any, t: any) => {
  if (!mandato) return t('form.notInformed');
  
  // If it's a simple string value, return it
  if (typeof mandato === 'string') return mandato;
  
  // If it has a valor property that's a string, return it
  if (mandato.valor && typeof mandato.valor === 'string') return mandato.valor;
  
  // Handle object structure with dates
  if (typeof mandato === 'object') {
    // Check the valor property first (it might contain the object structure)
    const mandateData = mandato.valor || mandato;
    
    // Format dates if available using the utility function
    const formatDate = (dateStr: string) => {
      if (!dateStr) return null;
      return formatDateOnlyToBrazilian(dateStr);
    };
    
    const startDate = formatDate(mandateData.data_inicio);
    const endDate = formatDate(mandateData.data_fim);
    
    if (startDate && endDate) {
      return `${startDate} - ${endDate}`;
    } else if (startDate && mandateData.esta_vigente) {
      return `${startDate} - ${t('form.present')}`;
    } else if (startDate) {
      return `${t('form.since')} ${startDate}`;
    } else if (mandateData.datas_mandato_nao_localizadas === true) {
      return t('form.datesNotFound');
    }
  }
  
  return t('form.undetermined');
};

// Helper component to display source information
const SourceInfo = ({ fonte, t }: { fonte: any; t: any }) => {
  if (!fonte) return null;
  
  return (
    <Collapsible>
      <CollapsibleTrigger className="flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800 mt-1">
        <Info size={12} />
        <span>{t('form.showSource')}</span>
        <ChevronRight size={12} className="transition-transform group-data-[state=open]:rotate-90" />
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-2 p-3 bg-blue-50 border border-blue-200 rounded-md">
        <div className="space-y-2 text-xs">
          {fonte.fonte && (
            <div>
              <span className="font-medium text-blue-800">Fonte:</span>
              <div className="text-blue-700 mt-1">{fonte.fonte}</div>
            </div>
          )}
          {fonte.trecho && (
            <div>
              <span className="font-medium text-blue-800">Trecho:</span>
              <div className="text-blue-700 mt-1 italic">"{fonte.trecho}"</div>
            </div>
          )}
          {fonte.justificativa && (
            <div>
              <span className="font-medium text-blue-800">Justificativa:</span>
              <div className="text-blue-700 mt-1">{fonte.justificativa}</div>
            </div>
          )}
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
};

export const ContractDataFormBR = ({ data }: ContractDataFormProps) => {
  const { t } = useTranslation();
  if (!data) return null;

  return (
    <Card className="w-full max-w-none">
      <CardHeader className="px-8 pt-8">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <FileText size={20} />
            {t("job.contractData")}
          </CardTitle>
        </div>
      </CardHeader>
      <CardContent className="space-y-6 px-8">
        
        {/* Company Information Section */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-3">
            <Building size={18} className="text-blue-600" />
            <h3 className="text-lg font-semibold">{t('form.companyInfo')}</h3>
          </div>
          
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">
                {t('form.companyName')}
              </label>
              <Input
                value={data.empresa?.nome || ''}
                readOnly
                className="bg-secondary border-border"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">
                {t('form.cnpj')}
              </label>
              <Input
                value={data.empresa?.cnpj || ''}
                readOnly
                className="bg-secondary border-border"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">
                {t('form.address')}
              </label>
              <Input
                value={data.empresa?.endereco || t('form.notInformed')}
                readOnly
                className="bg-secondary border-border"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-foreground/80 mb-1">
                {t('form.incorporationDate')}
              </label>
              <Input
                value={formatDateOnlyToBrazilian(data.empresa?.data_constituicao?.valor) || t('form.notInformed')}
                readOnly
                className="bg-secondary border-border"
              />
              <SourceInfo fonte={data.empresa?.data_constituicao?.fonte} t={t} />
            </div>
          </div>
        </div>

        {/* Separator */}
        <div className="border-t border-border"></div>

        {/* Contract Information Section */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-3">
            <Calendar size={18} className="text-green-600" />
            <h3 className="text-lg font-semibold">{t('form.contractInfo')}</h3>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-foreground/80 mb-1">
              {t('form.signingDate')}
            </label>
            <Input
              value={formatDateOnlyToBrazilian(data.contrato?.data_assinatura?.valor) || ''}
              readOnly
              className="bg-secondary border-border"
            />
            <SourceInfo fonte={data.contrato?.data_assinatura?.fonte} t={t} />
          </div>
        </div>

        {/* Separator */}
        <div className="border-t border-border"></div>

        {/* Administrators Section */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-3">
            <User size={18} className="text-purple-600" />
            <h3 className="text-lg font-semibold">{t('form.officers')}</h3>
          </div>
          
          {data.administradores?.map((admin: any, index: number) => (
            <Collapsible key={index} defaultOpen={false}>
              <div className="border-2 rounded-lg bg-secondary/50 shadow-sm">
                {/* Administrator Header - Now Clickable */}
                <CollapsibleTrigger className="w-full p-6 pb-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <User size={16} className="text-purple-600" />
                      <h4 className="text-md font-semibold text-foreground">
                        {admin.nome_completo}
                      </h4>
                    </div>
                    <ChevronDown size={16} className="text-muted-foreground transition-transform group-data-[state=closed]:rotate-180" />
                  </div>
                </CollapsibleTrigger>
                
                <CollapsibleContent>
                  <div className="px-6 pb-6">
                    {/* Separator line */}
                    <div className="border-b border-border mb-4"></div>
                    
                    <div className="space-y-3">
                <div>
                  <label className="block text-sm font-medium text-foreground/80 mb-1">
                    {t('form.name')}
                  </label>
                  <Input
                    value={admin.nome_completo || ''}
                    readOnly
                    className="bg-white border-border"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-foreground/80 mb-1">
                    {t('form.cpf')}
                  </label>
                  <Input
                    value={admin.cpf || ''}
                    readOnly
                    className="bg-white border-border"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-foreground/80 mb-1">
                    {t('form.position')}
                  </label>
                  <Input
                    value={admin.cargo?.valor || ''}
                    readOnly
                    className="bg-white border-border"
                  />
                  <SourceInfo fonte={admin.cargo?.fonte} t={t} />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-foreground/80 mb-1">
                    {t('form.term')}
                  </label>
                  <div className="flex items-center gap-2">
                    <Input
                      value={formatMandateDuration(admin.mandato, t)}
                      readOnly
                      className="bg-white border-border"
                    />
                    {admin.mandato?.valor?.esta_vigente && (
                      <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
                        {t('form.active')}
                      </Badge>
                    )}
                  </div>
                  <SourceInfo fonte={admin.mandato?.fonte} t={t} />
                </div>

                <div>
                  <label className="block text-sm font-medium text-foreground/80 mb-1">
                    {t('form.defaultGovernanceRestrictions')}
                  </label>
                  <Input
                    value={formatGovernanceRestriction(admin.restricao_governanca_padrao, t)}
                    readOnly
                    className="bg-red-50 border-red-200 text-red-800"
                  />
                  <SourceInfo fonte={admin.restricao_governanca_padrao?.fonte} t={t} />
                </div>

                {/* Powers Section */}
                {admin.poderes && admin.poderes.length > 0 && (
                  <div className="mt-4">
                    <Collapsible defaultOpen={false}>
                      <CollapsibleTrigger className="flex items-center gap-2 mb-3 w-full text-left hover:bg-secondary p-2 rounded transition-colors">
                        <Shield size={16} className="text-orange-600" />
                        <label className="block text-sm font-medium text-foreground">
                          {t('form.powers')} ({admin.poderes.length})
                        </label>
                        <ChevronDown className="h-4 w-4 ml-auto transition-transform duration-200" />
                      </CollapsibleTrigger>
                      
                      <CollapsibleContent>
                        <div className="space-y-3">
                          {admin.poderes.map((poder: any, pIndex: number) => (
                            <div key={pIndex} className="border rounded-md p-3 bg-white">
                              <div className="space-y-2">
                                <div>
                                  <label className="block text-xs font-medium text-muted-foreground mb-1">
                                    {t('form.powers')}
                                  </label>
                                  <Input
                                    value={poder.valor?.nome || ''}
                                    readOnly
                                    className="text-sm bg-secondary border-border"
                                  />
                                  <SourceInfo fonte={poder.fonte} t={t} />
                                </div>
                                
                                {poder.valor?.limitacao && (
                                  <div>
                                    <div className="flex items-center gap-2 mb-1">
                                      <label className="block text-xs font-medium text-muted-foreground">
                                        {t('form.limitation')}
                                      </label>
                                      {poder.valor.limitacao.tipo && (
                                        <Badge variant="outline" className={`text-xs ${getLimitacaoBadgeColor(poder.valor.limitacao.tipo)}`}>
                                          {poder.valor.limitacao.tipo}
                                        </Badge>
                                      )}
                                    </div>
                                    <Input
                                      value={formatLimitacao(poder.valor.limitacao)}
                                      readOnly
                                      className="text-sm bg-amber-50 border-amber-200 text-amber-800"
                                    />
                                  </div>
                                )}
                                
                                {poder.valor?.restricoes_governanca && poder.valor.restricoes_governanca.length > 0 && (
                                  <div>
                                    <label className="block text-xs font-medium text-muted-foreground mb-1">
                                      Restrições de governança
                                    </label>
                                    {/* Remove duplicates by filtering unique descriptions */}
                                    {poder.valor.restricoes_governanca
                                      .filter((restricao: any) => restricao && restricao.descricao) // Filter out null/undefined values first
                                      .filter((restricao: any, index: number, array: any[]) => 
                                        array.findIndex(r => r && r.descricao === restricao.descricao) === index
                                      )
                                      .map((restricao: any, rIndex: number) => (
                                        <div key={rIndex} className="mt-1">
                                          <div className="flex items-center gap-2 mb-1">
                                            {restricao.tipo && (
                                              <Badge variant="outline" className={`text-xs ${getGovernanceBadgeColor(restricao.tipo)}`}>
                                                {restricao.tipo}
                                              </Badge>
                                            )}
                                            {restricao.numero_minimo_assinaturas && (
                                              <Badge variant="outline" className="text-xs bg-secondary text-foreground border-border flex items-center gap-1">
                                                <PenTool size={10} />
                                                {restricao.numero_minimo_assinaturas} assinatura{restricao.numero_minimo_assinaturas > 1 ? 's' : ''}
                                              </Badge>
                                            )}
                                          </div>
                                          <Input
                                            value={restricao.descricao}
                                            readOnly
                                            className="text-sm bg-red-50 border-red-200 text-red-800"
                                          />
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
