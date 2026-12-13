const download = document.getElementById('download');
const releaseStatus = document.getElementById('release-status');
const installerNamespace = 'http://schemas.microsoft.com/appx/appinstaller/2021';

async function showReleaseIfAvailable() {
  const installerUrl = new URL(download.href);
  const response = await fetch(installerUrl, { cache: 'no-cache' });
  if (!response.ok || response.headers.get('content-type')?.split(';')[0] !== 'application/appinstaller') return;

  const installerDocument = new DOMParser().parseFromString(await response.text(), 'application/xml');
  const installer = installerDocument.documentElement;
  const mainPackage = installer.getElementsByTagNameNS(installerNamespace, 'MainPackage')[0];
  const version = installer.getAttribute('Version');
  if (
    installer.namespaceURI !== installerNamespace ||
    installer.localName !== 'AppInstaller' ||
    installer.getAttribute('Uri') !== installerUrl.href ||
    !/^\d{1,5}(?:\.\d{1,5}){3}$/.test(version ?? '') ||
    mainPackage?.getAttribute('Name') !== 'FreditPDF.Desktop' ||
    mainPackage.getAttribute('ProcessorArchitecture') !== 'x64' ||
    mainPackage.getAttribute('Version') !== version
  ) return;

  const packageUrl = new URL(`/releases/${version}/FreditPDF-x64.msix`, installerUrl);
  if (mainPackage.getAttribute('Uri') !== packageUrl.href) return;

  const packageResponse = await fetch(packageUrl, { method: 'HEAD' });
  if (!packageResponse.ok || packageResponse.headers.get('content-type')?.split(';')[0] !== 'application/msix') return;

  releaseStatus.textContent = `Versi ${version}`;
  download.hidden = false;
}

showReleaseIfAvailable().catch(() => {
  // The page keeps the waiting status when the browser cannot reach the release files.
});
