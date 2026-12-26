const remoteUrl = process.env.SPAWNDROID_WD_URL
  ? new URL(process.env.SPAWNDROID_WD_URL)
  : undefined;
if (process.env.SPAWNDROID_SESSION_ID && !remoteUrl) {
  throw new Error('Spawndroid did not supply a WebDriver endpoint.');
}
if (remoteUrl) {
  if (
    remoteUrl.protocol !== 'https:' ||
    remoteUrl.username ||
    remoteUrl.password
  ) {
    throw new Error('Spawndroid must provide an HTTPS WebDriver endpoint.');
  }
  if (
    (process.env.SEAMSCOPE_RIG ?? 'injected') !== 'injected' ||
    (process.env.SEAMSCOPE_CASE ?? 'healthy-threshold') !== 'healthy-threshold'
  ) {
    throw new Error('The Spawndroid workflow supports the healthy injected route.');
  }
  if (
    process.env.SPAWNDROID_APP_PACKAGE !== 'com.seamscope' ||
    !process.env.SPAWNDROID_UDID
  ) {
    throw new Error('Spawndroid did not supply the expected app and device identity.');
  }
  // The session URL contains a credential. Mask both the full URL and its path.
  if (process.env.GITHUB_ACTIONS === 'true') {
    console.log(`::add-mask::${remoteUrl.href}`);
    console.log(`::add-mask::${remoteUrl.pathname}`);
    const token = remoteUrl.pathname.split('/')[3];
    if (token) console.log(`::add-mask::${token}`);
  }
}
const deviceUdid = remoteUrl
  ? process.env.SPAWNDROID_UDID
  : process.env.SEAMSCOPE_DEVICE_UDID;
const externalAppium = process.env.SEAMSCOPE_APPIUM_EXTERNAL === 'true';
const appiumPort = Number(process.env.SEAMSCOPE_APPIUM_PORT ?? 4723);

export const config: WebdriverIO.Config = {
  runner: 'local',
  hostname: remoteUrl?.hostname ?? '127.0.0.1',
  port: remoteUrl ? Number(remoteUrl.port || 443) : appiumPort,
  protocol: remoteUrl ? 'https' : 'http',
  path: remoteUrl?.pathname ?? '/',
  specs: ['./test/**/*.e2e.ts'],
  maxInstances: 1,
  capabilities: [
    {
      platformName: 'Android',
      'appium:automationName': 'UiAutomator2',
      'appium:deviceName': process.env.SEAMSCOPE_DEVICE_NAME ?? 'Android',
      ...(deviceUdid ? {'appium:udid': deviceUdid} : {}),
      ...(remoteUrl
        ? {'appium:autoGrantPermissions': true}
        : {
            'appium:appPackage': 'com.seamscope',
            'appium:appActivity': '.MainActivity',
          }),
      'appium:noReset': true,
      'appium:newCommandTimeout': 120,
    },
  ],
  logLevel: remoteUrl ? 'warn' : 'info',
  ...(remoteUrl ? {maskingPatterns: '/\\/ci\\/[^/]+\\/([^/]+)\\/wd\\/hub/g'} : {}),
  framework: 'mocha',
  reporters: ['spec'],
  services: remoteUrl || externalAppium ? [] : [['appium', {command: 'appium'}]],
  waitforTimeout: Number(
    process.env.SEAMSCOPE_UI_TRANSITION_TIMEOUT_MS ?? 10_000,
  ),
  connectionRetryTimeout: 120_000,
  connectionRetryCount: remoteUrl ? 0 : 1,
  mochaOpts: {
    timeout: 60_000,
  },
};
