/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { Amplify } from "aws-amplify";
import { fetchAuthSession } from "aws-amplify/auth";
import { get, post } from "aws-amplify/api";
import { downloadData } from "aws-amplify/storage";
import { S3Client } from "@aws-sdk/client-s3";
import { Upload } from "@aws-sdk/lib-storage";
import { getErrorMessage } from "./utils";
import { Job, JobDetails } from "@/types";

const env = import.meta.env;
const apiName = env.VITE_API_NAME;

Amplify.configure(
  {
    Auth: {
      Cognito: {
        userPoolId: env.VITE_COGNITO_USER_POOL_ID,
        userPoolClientId: env.VITE_COGNITO_USER_POOL_CLIENT_ID,
        identityPoolId: env.VITE_COGNITO_IDENTITY_POOL_ID,
      },
    },
    API: {
      REST: {
        [apiName]: {
          endpoint: env.VITE_API_GATEWAY_REST_API_ENDPOINT,
          region: env.VITE_REGION_NAME,
        },
      },
    },
    Storage: {
      S3: {
        bucket: env.VITE_S3_BUCKET_NAME,
        region: env.VITE_REGION_NAME,
      },
    },
  },
  {
    API: {
      REST: {
        headers: async () => ({
          Authorization: (await fetchAuthSession()).tokens?.idToken?.toString() as string,
          "x-api-key": env.VITE_API_GATEWAY_API_KEY,
        }),
      },
    },
  },
);

export async function getJobs(): Promise<Job[]> {
  try {
    const { body } = await get({ apiName, path: "/jobs" }).response;
    return body.json() as Promise<Job[]>;
  } catch (e: unknown) {
    console.log("GET call failed: ", getErrorMessage(e));
    return [];
  }
}

export async function getJob(jobId: string): Promise<JobDetails> {
  try {
    const { body } = await get({ apiName, path: `/jobs/${jobId}` }).response;
    return body.json() as Promise<JobDetails>;
  } catch (e: unknown) {
    console.error("GET job failed:", getErrorMessage(e));
    throw e;
  }
}

export async function uploadDocument(file: File | Blob, filename: string, onProgress?: (progress: number) => void) {
  try {
    console.log("📤 Uploading document to S3:", filename, `(${file.size} bytes)`);
    
    const session = await fetchAuthSession();
    if (!session.credentials) {
      throw new Error("No credentials available");
    }

    const s3Client = new S3Client({
      region: env.VITE_REGION_NAME,
      credentials: session.credentials,
    });

    const upload = new Upload({
      client: s3Client,
      params: {
        Bucket: env.VITE_S3_BUCKET_NAME,
        Key: filename,
        Body: file,
        ContentType: "application/pdf",
        ExpectedBucketOwner: env.VITE_AWS_ACCOUNT_ID,
      },
    });

    upload.on("httpUploadProgress", (progress) => {
      if (progress.loaded && progress.total) {
        const percent = Math.round((progress.loaded / progress.total) * 100);
        console.log(`Upload progress: ${percent}%`);
        onProgress?.(percent);
      }
    });

    await upload.done();
    console.log("✅ Document uploaded successfully:", filename);
    
    return { status: 200, data: { key: filename } };
  } catch (e: unknown) {
    console.log("S3 upload failed: ", getErrorMessage(e));
    throw e;
  }
}

export async function getDocument(s3Key: string) {
  try {
    console.log("📁 Downloading document from S3 using Amplify Storage:", s3Key);
    
    // Use Amplify Storage to download directly from S3
    // The file path in S3 is: {s3Key} (root bucket folder)
    const downloadResult = await downloadData({
      path: s3Key,
    }).result;
    
    console.log("✅ Download completed, converting to ArrayBuffer...");
        
    const arrayBuffer = await (downloadResult.body as any).arrayBuffer();
    
    console.log("✅ ArrayBuffer created, size:", arrayBuffer.byteLength, "bytes");
    
    return {
      body: {
        arrayBuffer: () => Promise.resolve(arrayBuffer)
      }
    };
  } catch (e: unknown) {
    console.error("❌ Amplify Storage download failed:", e);
    console.log("Amplify Storage download failed: ", getErrorMessage(e));
    throw e; // Re-throw to handle in component
  }
}

export async function createJob(s3Key: string) {
  try {
    const { body } = await post({
      apiName,
      path: "/jobs",
      options: {
        body: { s3Key },
      },
    }).response;
    return body.json();
  } catch (e: unknown) {
    console.log("POST call failed: ", getErrorMessage(e));
  }
}
