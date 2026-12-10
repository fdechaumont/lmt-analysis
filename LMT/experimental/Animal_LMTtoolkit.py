'''
Created by Nicolas Torquet at 16/02/2024
torquetn@igbmc.fr
Copyright: CNRS - INSERM - UNISTRA - ICS - IGBMC
CNRS - Mouse Clinical Institute
PHENOMIN, CNRS UMR7104, INSERM U964, Université de Strasbourg
Code under GPL v3.0 licence

Code derived from Animal code
Compatible with LMT-toolkit
'''


from lmtanalysis.Animal import *




class AnimalToolkit(Animal):

    def __init__(self, ID, RFID, NAME=None, GENOTYPE=None, TREATMENT=None, AGE=None, SEX=None, STRAIN=None, SETUP=None,
                 conn=None, animalType=AnimalType.MOUSE):
        self.baseId = ID
        self.RFID = RFID
        self.genotype = GENOTYPE
        self.name = NAME
        self.age = AGE
        self.sex = SEX
        self.strain = STRAIN
        self.setup = SETUP
        self.treatment = TREATMENT
        self.conn = conn
        self.detectionDictionary = {}
        self.parameters = None
        self.setAnimalType(animalType)


    def getTrajectory(self, maskingEventTimeLine=None):
        keyList = sorted(self.detectionDictionary.keys())

        if maskingEventTimeLine != None:
            keyList = maskingEventTimeLine.getDictionary()

        trajectory = {}

        for key in keyList:
            coordinates = self.detectionDictionary.get(key)
            trajectory[key] = (coordinates.massX, -coordinates.massY)

        return trajectory


    def getDistancePerBinSpecZone(self, binFrameSize, minFrame=0, maxFrame=None, xa=None, ya=None, xb=None, yb=None):
        '''
        Return the distance per timebin in a specific zone (for example, the center of the cage)
        '''
        distanceList = []
        t = minFrame
        if maxFrame == None:
            maxFrame = self.getMaxDetectionT()
        while ( t < maxFrame ):
            distanceBin = self.getDistanceSpecZone(t , t+binFrameSize, xa, ya, xb, yb)
            print( "Distance bin n:{} value:{}".format ( t , distanceBin ) )
            distanceList.append( distanceBin )
            t=t+binFrameSize

        return distanceList


    def getTimePerBinSpecZone(self, binFrameSize, minFrame=0, maxFrame=None, xa=None, ya=None, xb=None, yb=None):
        '''
        Return the time in second per timebin in a specific zone (for example, the center of the cage)
        '''
        timeList = []
        t = minFrame
        if maxFrame == None:
            maxFrame = self.getMaxDetectionT()
        while ( t < maxFrame ):
            nbOfFramesBin = self.getCountFramesSpecZone(t , t+binFrameSize, xa, ya, xb, yb)
            print( "Number of frames bin n:{} value:{}".format ( t , nbOfFramesBin ) )
            timeList.append( nbOfFramesBin / 30 ) # convertion frames in seconds
            t=t+binFrameSize

        return timeList


    def getDistanceSpecZoneFlickering(self, tmin=0, tmax=None, xa=None, ya=None, xb=None, yb=None):
        flicker_frames = EventTimeLine(
            conn= self.conn,
            eventName= "Flickering",
            idA= self.baseId
        ).getDictionary()

        stop_frames = EventTimeLine(
            conn= self.conn,
            eventName= "Stop",
            idA= self.baseId
        ).getDictionary()

        filters_frames = flicker_frames|stop_frames

        distance = 0
        skip_next = False
        for t in range(tmin+1, tmax):
            if t in filters_frames:
                if skip_next:
                    continue
                skip_next = True
            else:
                skip_next = False

            a = self.detectionDictionary.get(t-1)
            b = self.detectionDictionary.get(t)

            if b is None or a is None:
                continue

            if (b == None):
                continue

            if (a.massX<xa or a.massX>xb or a.massY<ya or a.massY>yb or b.massX<xa or b.massX>xb or b.massY<ya or b.massY>yb):
                #if the animal is not in the zone, then the distance is not computed
                continue

            if (math.hypot( a.massX - b.massX, a.massY - b.massY )>85.5): #if the distance calculated between two frames is too large, discard
                continue

            distance += math.hypot( a.massX - b.massX, a.massY - b.massY ) #add the distance to the previously calculated distance

        distance *= self.parameters.scaleFactor #convert the distance in cm

        return distance


class AnimalPoolToolkit(AnimalPool):
    """
    Manages an experiment.
    """

    def __init__(self):
        AnimalPool.__init__(self)



    def loadAnimals(self, conn):

        print("Loading animals.")
        cursor = conn.cursor()
        self.conn = conn

        # check experiment parameters

        # Check the number of row available in base
        query = "SELECT * FROM ANIMAL"
        cursor.execute(query)
        field_names = [i[0] for i in cursor.description]
        # print("Fields available in lmtanalysis: ", field_names)

        rows = cursor.fetchall()

        cursor.close()

        self.animalDictionary.clear()
        print("----------------")
        print(type(field_names))
        for row in rows:
            animal = None
            animalPrep = {}
            for index, field in enumerate(field_names):
                animalPrep[field] = row[index]
            animal = AnimalToolkit(**animalPrep, conn=conn)

            if (animal != None):
                self.animalDictionary[animal.baseId] = animal
                print(animal)
            else:
                print("Animal loader : error while loading animal.")

    def getSexList(self):
        sexes = {}

        for k in self.animalDictionary:
            animal = self.animalDictionary[k]
            sexes[animal.sex] = True

        return sexes.keys()


    def getTreatmentList(self):
        treatments = {}

        for k in self.animalDictionary:
            animal = self.animalDictionary[k]
            treatments[animal.treatment] = True

        return treatments.keys()