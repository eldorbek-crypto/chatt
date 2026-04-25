const low = require('lowdb');
const FileSync = require('lowdb/adapters/FileSync');

console.log('DB adapter yuklanmoqda...');
const adapter = new FileSync('db.json');
console.log('DB yuklanmoqda...');
const db = low(adapter);
console.log('DB yuklandi.');

// Set some defaults (required if your JSON file is empty)
db.defaults({ users: [], settings: {} })
  .write();

const dbHelper = {
  getUser: (userId) => {
    return db.get('users').find({ id: userId }).value();
  },
  addUser: (user) => {
    const existingUser = db.get('users').find({ id: user.id }).value();
    if (!existingUser) {
      db.get('users').push({ 
        id: user.id, 
        username: user.username, 
        xp: 0, 
        joinDate: new Date().toISOString() 
      }).write();
    }
  },
  addXp: (userId, amount = 1) => {
    db.get('users')
      .find({ id: userId })
      .assign({ xp: (db.get('users').find({ id: userId }).value()?.xp || 0) + amount })
      .write();
  },
  getAllUsers: () => {
    return db.get('users').value();
  }
};

module.exports = dbHelper;
