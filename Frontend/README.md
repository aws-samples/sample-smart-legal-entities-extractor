# Contract Data Extractor - Frontend

Copyright 2024 Amazon.com, Inc. or its affiliates. All Rights Reserved.

Licensed under the MIT License. See the LICENSE file for details.

Welcome to the demo frontend application. This application allows you to upload PDF contracts and view the extracted contract data, including company information, administrators, and their powers and authorities.

## 🎯 Features

- **PDF Contract Upload**: Upload PDF contracts for data extraction
- **Dual Data Views**: 
  - **Form View**: Clean, structured form interface with Portuguese labels
  - **JSON View**: Interactive tree structure with search and source information
- **PDF Viewer**: Integrated PDF viewer with zoom controls and navigation
- **Source Verification**: "Mostrar fonte" functionality to see where data was extracted from
- **Portuguese Localization**: Complete Brazilian Portuguese interface
- **Real-time Status**: Track processing status with Step Functions integration

## 🎬 Demo Video

See the application in action! This automated demo shows the complete workflow from contract upload through data extraction and visualization:

[![Upload Workflow Demo](video-demos/videos/upload-workflow-Upload-and-extract-contract-workflow-chromium.gif)](video-demos/videos/upload-workflow-Upload-and-extract-contract-workflow-chromium.mp4)

*Click the image above to view the full-quality video (MP4, 2.6 MB)*

The demo showcases:
- Uploading a PDF contract
- Monitoring job processing status
- Viewing extracted data in Form View
- Switching to JSON View for detailed inspection

> **Note**: Demo videos are generated automatically using Playwright. See the [video-demos](video-demos/) directory for more information on creating your own demo videos.

## 🏗 Architecture

This frontend is part of a comprehensive contract data extraction system. For complete system architecture, data flow diagrams, and security design, see the [Backend Architecture Documentation](../Backend/documentation/architecture.png).

## 🛠 Technologies

- **React + TypeScript** (through Vite)
- **Amplify UI** (authentication flow)
- **TailwindCSS** (styling)
- **shadcn/ui** (custom components)
- **react-pdf** (PDF rendering)
- **Lucide React** (icons)

## 📋 Prerequisites

- Node.js/pnpm
- The deployed backend stack
- At least one user added to the Amazon Cognito User Pool (required for authenticated API calls)

## 🔒 Security Requirements

This frontend application requires a securely configured backend. See the [Backend README Security section](../Backend/README.md#-shared-responsibility-model) for comprehensive security requirements including:
- AWS account security configuration
- S3 bucket encryption and access controls  
- Cognito User Pool security settings
- IAM policies and least privilege access
- Network security and monitoring requirements

### AI Security Considerations

This application uses AI services for document processing. The backend implements security controls including input validation, output sanitization, and responsible AI practices. Users should verify AI-generated results and ensure uploaded documents comply with their data handling policies. See the Backend documentation for detailed AI security implementation.

## 🚀 Setup and Run

1. **Backend Deployment**: Ensure your backend stack is successfully deployed before configuring the frontend. The environment configuration depends on CloudFormation stack outputs from your deployed backend.

2. **Install Dependencies**:
   ```shell
   pnpm install
   ```

3. **Environment Setup**: You have two options to configure your environment:

   ### Option A: Automatic Generation (Recommended)
   
   After deploying your backend stack, automatically generate the `.env` file from CloudFormation outputs:

   ```shell
   pnpm generate:env
   ```

   This will fetch the configuration from your `SmartLegalEntityExtractorBackendStack` and create a `.env` file.

   **Custom stack name or region:**
   ```shell
   pnpm exec tsx generate-frontend-env.ts MyCustomStackName .env us-west-2
   ```

   **Prerequisites for automatic generation:**
   - AWS credentials configured (via `aws configure` or environment variables)
   - CloudFormation read permissions
   - Backend stack successfully deployed

   ### Option B: Manual Configuration
   
   Create a `.env` file by duplicating the included `example.env` and replace the property values with the values retrieved from your CloudFormation stack outputs:

   **Security Note:** The `.env` file contains configuration data and should not be committed to version control. While most values are non-sensitive configuration, the API Gateway API key (if used) should be treated as sensitive. The `.env` file is already included in `.gitignore`.

   ```properties
   VITE_REGION_NAME="<REGION_NAME>"
   VITE_AWS_ACCOUNT_ID="<AWS_ACCOUNT_ID>"
   VITE_COGNITO_USER_POOL_ID="<COGNITO_USER_POOL_ID>"
   VITE_COGNITO_USER_POOL_CLIENT_ID="<COGNITO_USER_POOL_CLIENT_ID>"
   VITE_COGNITO_IDENTITY_POOL_ID="<COGNITO_IDENTITY_POOL_ID>"
   VITE_S3_BUCKET_NAME="<CONTRACT_BUCKET_NAME>"
   VITE_API_GATEWAY_REST_API_ENDPOINT="<API_GATEWAY_REST_API_ENDPOINT>"
   VITE_API_NAME="RestAPI"
   VITE_APP_NAME="Firmas e Poderes"
   VITE_APP_LOGO_URL=""
   ```

4. **Start Development Server**:
   ```shell
   pnpm dev
   ```

   A URL like `http://localhost:5173/` will be displayed, so you can open the web application from your browser.

## 📖 How to Analyze a Contract

1. **Upload Contract**: Click the file input button and select a PDF contract file
2. **Processing**: The contract analysis starts automatically and a new entry appears in the jobs table
3. **Monitor Status**: Watch the status change from "Processando" to "Concluído"
4. **View Results**: Click on completed jobs to view the extracted contract data

### Job Statuses (Portuguese)
- **Processando**: Currently being processed
- **Concluído**: Successfully completed
- **Falhou**: Processing failed
- **Cancelado**: Processing was cancelled
- **Aguardando Reexecução**: Pending redrive

## 🔍 Contract Data Views

### Form View (Default)
- **Clean Interface**: Structured form with labeled fields
- **Portuguese Labels**: All field names in Brazilian Portuguese
- **Organized Sections**: 
  - Informações da Empresa (Company Information)
  - Informações do Contrato (Contract Information)
  - Administradores (Administrators)
- **Source Information**: Click "Mostrar fonte" to see data sources
- **Collapsible Administrators**: Each administrator can be expanded/collapsed

### JSON View
- **Interactive Tree**: Expandable/collapsible JSON structure
- **Search Functionality**: Search through JSON content
- **Source Toggle**: Show/hide fonte (source) information
- **Copy to Clipboard**: Copy JSON data
- **Full Expansion**: All sections expanded by default

## 🎨 UI Features

### PDF Viewer
- **Zoom Controls**: Zoom in/out with percentage display
- **Reset Zoom**: Return to 100% zoom
- **Page Navigation**: Navigate through multi-page documents

### Responsive Design
- **50/50 Layout**: Balanced PDF viewer and data viewer
- **Mobile Friendly**: Responsive design for different screen sizes
- **Optimized Spacing**: Proper vertical space utilization

## 🌐 Localization

The application is fully localized for Brazilian Portuguese:
- **Application Title**: "Firmas e Poderes"
- **Table Headers**: Arquivo, Enviado em, Concluído em, Status
- **Form Labels**: All contract data fields in Portuguese
- **Button Labels**: Proper Portuguese translations
- **Status Messages**: Localized status indicators

## ⚠️ Security Responsibilities

This application follows the AWS Shared Responsibility Model. Understanding the division of responsibilities is crucial for secure deployment:

**Customer Responsibilities ("Security IN the Cloud"):**
You are responsible for securing your deployment of this application, including:
- Configuring and maintaining AWS infrastructure security (S3, Cognito, API Gateway)
- Implementing and enforcing access controls and IAM policies  
- Enabling encryption, monitoring, and logging
- Managing user authentication and authorization
- Performing security assessments and penetration testing
- Maintaining security patches and dependency updates
- Protecting credentials and API keys
- Compliance with applicable regulations (GDPR, HIPAA, etc.)

AWS operates under the [Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/): AWS secures the infrastructure, you secure your configuration and data.

**As-Is Disclaimer:**
The work is provided "AS IS" without warranties or conditions of any kind, either express or implied, including warranties or conditions of merchantability. See LICENSE file for complete terms.
