# Requirements Document

## Introduction

This document specifies the requirements for an automated video generation system that demonstrates the contract data extraction application's key features and workflows. The system will use Playwright to automate browser interactions and record videos showcasing various use cases, from contract upload through data extraction and visualization.

## Glossary

- **Playwright**: A browser automation framework that enables programmatic control of web browsers and supports video recording
- **Video Automation System**: The automated testing and recording infrastructure that captures application workflows as video demonstrations
- **Contract Extraction Application**: The web application that processes PDF contracts and extracts structured entity data
- **Use Case Scenario**: A specific workflow or feature demonstration that will be recorded as a video
- **Sample Contract**: PDF contract files used for demonstration purposes in video recordings
- **Recording Configuration**: Settings that control video quality, resolution, frame rate, and output format

## Requirements

### Requirement 1

**User Story:** As a product manager, I want to generate automated demo videos of the contract extraction workflow, so that I can showcase the application's capabilities to stakeholders without manual recording.

#### Acceptance Criteria

1. WHEN the video automation system starts THEN the system SHALL launch the contract extraction application in a controlled browser environment
2. WHEN a use case scenario is executed THEN the system SHALL record all browser interactions as a video file
3. WHEN the recording completes THEN the system SHALL save the video file with a descriptive filename including the scenario name and timestamp
4. WHEN multiple scenarios are configured THEN the system SHALL execute and record each scenario sequentially
5. WHEN a scenario execution fails THEN the system SHALL capture a screenshot and error details for debugging

### Requirement 10

**User Story:** As a documentation maintainer, I want videos generated in formats suitable for embedding in README files, so that repository visitors can see demos directly in the documentation.

#### Acceptance Criteria

1. WHEN videos are generated THEN the system SHALL produce output in MP4 format with H.264 codec for broad compatibility
2. WHEN GitHub README embedding is desired THEN the system SHALL optionally convert videos to animated GIF format for inline display
3. WHEN video conversion is required THEN the system SHALL use FFmpeg via Docker container without requiring local installation
4. WHEN generating GIFs THEN the system SHALL optimize file size while maintaining acceptable visual quality for README embedding
5. WHERE both formats are requested THEN the system SHALL generate MP4 for full quality and GIF for README preview with a link to the full video

### Requirement 2

**User Story:** As a content creator, I want to create new demo videos by simply adding a PDF contract and minimal configuration, so that I can quickly generate videos for new use cases without writing code.

#### Acceptance Criteria

1. WHEN a new PDF contract is added to the contracts directory THEN the system SHALL automatically detect it as available for video generation
2. WHEN a simple scenario configuration is created THEN the system SHALL require only the contract filename and basic metadata
3. WHEN no custom configuration is provided THEN the system SHALL use sensible defaults for video settings and workflow steps
4. WHEN a scenario is executed THEN the system SHALL generate a video file named after the contract and scenario
5. WHERE multiple contracts exist THEN the system SHALL allow generating videos for all contracts with a single command

### Requirement 9

**User Story:** As a developer, I want sample PDF contracts organized in a dedicated directory, so that adding new demo contracts is straightforward.

#### Acceptance Criteria

1. WHEN the contracts directory is created THEN the system SHALL store sample PDF contracts at a well-known location
2. WHEN a new contract is added THEN the system SHALL require only copying the PDF file to the contracts directory
3. WHEN scenarios reference contracts THEN the system SHALL use simple filenames without full paths
4. WHEN the contracts directory is managed THEN the system SHALL include a README explaining how to add new contracts
5. WHERE contracts are version controlled THEN the system SHALL use gitignore to exclude generated videos but include sample PDFs

### Requirement 3

**User Story:** As a QA engineer, I want the system to demonstrate the complete contract upload and extraction workflow, so that viewers can see the end-to-end process.

#### Acceptance Criteria

1. WHEN the upload workflow scenario executes THEN the system SHALL navigate to the home page and interact with the upload interface
2. WHEN a PDF contract is uploaded THEN the system SHALL monitor the job status table until processing completes
3. WHEN the job status changes to "Concluído" THEN the system SHALL click on the completed job to view results
4. WHEN viewing extraction results THEN the system SHALL demonstrate both Form View and JSON View
5. WHEN the "Mostrar fonte" feature is available THEN the system SHALL interact with source verification controls

### Requirement 4

**User Story:** As a content creator, I want videos to include realistic timing and interactions, so that demonstrations appear natural and are easy to follow.

#### Acceptance Criteria

1. WHEN the system performs user interactions THEN the system SHALL introduce human-like delays between actions
2. WHEN scrolling through content THEN the system SHALL scroll smoothly at a readable pace
3. WHEN hovering over interactive elements THEN the system SHALL pause briefly to highlight the element
4. WHEN typing text input THEN the system SHALL simulate realistic typing speed with character-by-character entry
5. WHEN waiting for asynchronous operations THEN the system SHALL display loading states until completion

### Requirement 5

**User Story:** As a developer, I want the automation system to handle authentication before recording starts, so that videos focus on application features without showing the login process.

#### Acceptance Criteria

1. WHEN the automation system initializes THEN the system SHALL authenticate using test credentials before starting video recording
2. WHEN authentication completes successfully THEN the system SHALL establish an authenticated session for all scenarios
3. WHEN video recording begins THEN the system SHALL start from the authenticated home page with the user already logged in
4. WHEN multiple scenarios execute THEN the system SHALL reuse the authenticated session without re-authenticating
5. WHEN authentication fails during setup THEN the system SHALL report the error and abort before any recording starts

### Requirement 6

**User Story:** As a content creator, I want the system to wait for extraction to complete and data to appear, so that videos capture the full workflow without manual intervention.

#### Acceptance Criteria

1. WHEN viewing extracted contract data THEN the system SHALL wait for company information fields to be populated
2. WHEN viewing administrator data THEN the system SHALL wait for administrator entries to appear in the UI
3. WHEN waiting for data to load THEN the system SHALL use reasonable timeouts to handle varying processing times
4. WHEN data fails to appear within the timeout THEN the system SHALL capture a screenshot and report the timeout
5. WHEN data appears successfully THEN the system SHALL continue recording the demonstration

### Requirement 7

**User Story:** As a developer, I want the system to demonstrate PDF viewer interactions, so that videos showcase the document viewing capabilities.

#### Acceptance Criteria

1. WHEN the PDF viewer loads THEN the system SHALL wait for the document to render completely
2. WHEN demonstrating zoom controls THEN the system SHALL interact with zoom in, zoom out, and reset buttons
3. WHEN the PDF has multiple pages THEN the system SHALL navigate through pages using the page controls
4. WHEN viewing the PDF alongside extracted data THEN the system SHALL demonstrate the split-view layout
5. WHEN the source verification feature is used THEN the system SHALL show how extracted data links to PDF content

### Requirement 8

**User Story:** As a developer, I want clear documentation and simple commands, so that anyone on the team can generate demo videos without deep technical knowledge.

#### Acceptance Criteria

1. WHEN the project includes a README THEN the system SHALL document setup instructions with step-by-step commands
2. WHEN generating videos THEN the system SHALL provide a simple CLI command that accepts the contract filename
3. WHEN the CLI is invoked THEN the system SHALL display progress information and the output video location
4. WHEN adding a new contract THEN the system SHALL require only copying the PDF and running a single command
5. WHERE advanced customization is needed THEN the system SHALL provide optional configuration files with clear examples

### Requirement 10

**User Story:** As a content creator, I want a streamlined workflow to create videos for new contracts, so that I can generate demos in minutes rather than hours.

#### Acceptance Criteria

1. WHEN creating a video for a new contract THEN the system SHALL require only three steps: copy PDF, run command, get video
2. WHEN the command executes THEN the system SHALL handle authentication, upload, processing wait, and result viewing automatically
3. WHEN the video is generated THEN the system SHALL save it to a predictable output directory with a clear naming convention
4. WHEN multiple videos are needed THEN the system SHALL support batch processing of all contracts in the directory
5. WHERE the application is not running THEN the system SHALL provide clear error messages with instructions to start the dev server
