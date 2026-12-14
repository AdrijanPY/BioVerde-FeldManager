'use strict';
const {initializeApp} = require('firebase-admin/app');
const {getAuth} = require('firebase-admin/auth');
const {getFirestore} = require('firebase-admin/firestore');
const {onCall, HttpsError} = require('firebase-functions/v2/https');
const {defineString} = require('firebase-functions/params');
const {reset} = require('./reset');
initializeApp();
const owner = defineString('RESET_ADMIN_UID');
exports.managerReset = onCall({region:'europe-west1', maxInstances:2, timeoutSeconds:90}, async req => {
  if (!req.auth || !owner.value() || req.auth.uid !== owner.value()) {
    throw new HttpsError('permission-denied','admin');
  }
  const token = req.rawRequest.headers.authorization.split(' ')[1];
  const actor = await getAuth().verifyIdToken(token,true);
  if (actor.uid !== owner.value() || actor.firebase.sign_in_provider !== 'password') {
    throw new HttpsError('permission-denied','password');
  }
  return reset(getFirestore(), actor, req.data);
});
